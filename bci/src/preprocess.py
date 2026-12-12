"""Configurable EEG signal preprocessing, epoching, artifact rejection, and caching."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import mne
import numpy as np
import yaml
from scipy.signal import butter, sosfiltfilt

from bci.src.loader import LoadedRecording, UnsupportedEEGInputError

logger = logging.getLogger("bci.preprocess")


@dataclass
class PreprocessedData:
    dataset_id: str
    subject: str
    task_mode: str
    sfreq: float
    ch_names: list[str]
    X_bp: np.ndarray        # shape: (n_epochs, n_channels, n_times), band-passed (e.g. 8-30 Hz)
    X_broad: np.ndarray     # shape: (n_epochs, n_channels, n_times), broadband resampled for PSD
    y: np.ndarray           # integer class labels, shape: (n_epochs,)
    label_names: list[str]  # string label per epoch
    event_id: dict[str, int]
    n_total_epochs: int
    n_dropped_epochs: int


def load_bci_config(config_path: str | Path = "bci/configs/default.yaml") -> dict[str, Any]:
    path = Path(config_path)
    if not path.is_absolute() and not path.exists():
        path = Path(__file__).resolve().parents[2] / path
    if not path.exists():
        raise FileNotFoundError(f"BCI config not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _config_hash(prep_cfg: dict[str, Any], task_mode: str) -> str:
    payload = json.dumps({"prep": prep_cfg, "task_mode": task_mode}, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def get_cache_path(
    canonical_id: str,
    config: dict[str, Any],
    cache_dir: str | Path,
) -> Path:
    ds_cfg = config.get("dataset", {})
    prep_cfg = config.get("preprocessing", {})
    task_mode = ds_cfg.get("task_mode", "3class")
    cfg_hash = _config_hash(prep_cfg, task_mode)
    return Path(cache_dir) / f"{canonical_id}_{task_mode}_{cfg_hash}.joblib"


def load_cached_preprocessed(
    canonical_id: str,
    config: dict[str, Any],
    cache_dir: str | Path | None,
) -> PreprocessedData | None:
    if cache_dir is None:
        return None
    cache_file = get_cache_path(canonical_id, config, cache_dir)
    if cache_file.exists():
        logger.debug("Loading cached preprocessed epochs from %s", cache_file)
        return joblib.load(cache_file)
    return None


def bandpass_scipy_sos(
    data: np.ndarray,
    sfreq: float,
    low_hz: float,
    high_hz: float,
    order: int = 4,
) -> np.ndarray:
    """Zero-phase Butterworth band-pass filter via SciPy sosfiltfilt."""
    nyq = 0.5 * sfreq
    low = low_hz / nyq
    high = high_hz / nyq
    if not (0 < low < high < 1):
        raise ValueError(f"Invalid bandpass range ({low_hz}, {high_hz}) for sfreq={sfreq} Hz.")
    sos = butter(order, [low, high], btype="bandpass", output="sos")
    return sosfiltfilt(sos, data, axis=-1)


def preprocess_recording(
    recording: LoadedRecording,
    config: dict[str, Any],
    cache_dir: str | Path | None = None,
    use_cache: bool = True,
) -> PreprocessedData:
    """Preprocess an EEG recording into clean band-passed and broadband epochs."""
    ds_cfg = config.get("dataset", {})
    prep_cfg = config.get("preprocessing", {})
    task_mode = ds_cfg.get("task_mode", "3class")

    cache_file: Path | None = None
    if cache_dir is not None:
        cfg_hash = _config_hash(prep_cfg, task_mode)
        cache_root = Path(cache_dir)
        cache_root.mkdir(parents=True, exist_ok=True)
        cache_file = cache_root / f"{recording.dataset_id}_{task_mode}_{cfg_hash}.joblib"
        if use_cache and cache_file.exists():
            logger.debug("Loading cached preprocessed epochs from %s", cache_file)
            return joblib.load(cache_file)

    raw = recording.raw.copy().pick("eeg")
    if len(raw.ch_names) == 0:
        raise UnsupportedEEGInputError(f"No EEG channels present in {recording.dataset_id}.")

    data_check = raw.get_data()
    if not np.isfinite(data_check).all():
        logger.warning("Non-finite samples detected in %s; interpolating/zeroing NaNs.", recording.dataset_id)
        raw._data = np.nan_to_num(data_check, nan=0.0, posinf=0.0, neginf=0.0)

    if prep_cfg.get("apply_notch", False):
        notch_hz = float(prep_cfg.get("notch_freq_hz", 50.0))
        if notch_hz < 0.5 * float(raw.info["sfreq"]):
            raw.notch_filter(freqs=[notch_hz], verbose="ERROR")

    resample_hz = float(prep_cfg.get("resample_hz", 256.0))
    events = recording.events.copy()
    if abs(float(raw.info["sfreq"]) - resample_hz) > 1e-3:
        raw, events = raw.resample(sfreq=resample_hz, events=events, verbose="ERROR")

    tmin = float(prep_cfg.get("tmin_sec", -1.0))
    tmax = float(prep_cfg.get("tmax_sec", 0.5))
    baseline = prep_cfg.get("baseline", None)
    if isinstance(baseline, list):
        baseline = tuple(baseline)

    # Broadband epochs (for full 5-band Welch PSD)
    epochs_broad = mne.Epochs(
        raw,
        events=events,
        event_id=recording.event_id,
        tmin=tmin,
        tmax=tmax,
        baseline=baseline,
        preload=True,
        verbose="ERROR",
        on_missing="ignore",
    )

    if len(epochs_broad) == 0:
        raise UnsupportedEEGInputError(
            f"Epoching [{tmin}, {tmax}]s produced 0 valid epochs for {recording.dataset_id}."
        )

    # Band-pass filter (8-30 Hz by default)
    low_hz = float(prep_cfg.get("bandpass_low_hz", 8.0))
    high_hz = float(prep_cfg.get("bandpass_high_hz", 30.0))
    filter_method = str(prep_cfg.get("filter_method", "fir")).lower()

    raw_bp = raw.copy()
    if filter_method == "iir":
        raw_bp._data = bandpass_scipy_sos(raw_bp.get_data(), sfreq=resample_hz, low_hz=low_hz, high_hz=high_hz)
    else:
        raw_bp.filter(l_freq=low_hz, h_freq=high_hz, method="fir", verbose="ERROR")

    epochs_bp = mne.Epochs(
        raw_bp,
        events=events,
        event_id=recording.event_id,
        tmin=tmin,
        tmax=tmax,
        baseline=baseline,
        preload=True,
        verbose="ERROR",
        on_missing="ignore",
    )

    X_bp = epochs_bp.get_data(copy=True)
    X_broad = epochs_broad.get_data(copy=True)
    y_raw = epochs_bp.events[:, 2].astype(int)

    # Align if MNE dropped any boundary epoch in one vs the other
    n_total = len(X_bp)
    reject_thresh = prep_cfg.get("reject_peak_to_peak_v", 150.0e-6)
    dropped = 0
    if reject_thresh is not None:
        thresh = float(reject_thresh)
        ptp = (X_bp.max(axis=-1) - X_bp.min(axis=-1)).max(axis=-1)
        keep_mask = ptp <= thresh
        n_kept = int(keep_mask.sum())
        if n_kept == 0:
            logger.warning(
                "%s: all %d epochs exceeded %.1f uV threshold (median ptp=%.1f uV); retaining epochs without hard drop.",
                recording.dataset_id,
                n_total,
                thresh * 1e6,
                float(np.median(ptp)) * 1e6,
            )
        else:
            dropped = n_total - n_kept
            if dropped > 0:
                logger.info(
                    "%s: rejected %d/%d bad epochs exceeding %.1f uV peak-to-peak.",
                    recording.dataset_id,
                    dropped,
                    n_total,
                    thresh * 1e6,
                )
            X_bp = X_bp[keep_mask]
            X_broad = X_broad[keep_mask]
            y_raw = y_raw[keep_mask]

    inv_event_id = {v: k for k, v in recording.event_id.items()}
    label_names = [inv_event_id[int(code)] for code in y_raw]

    result = PreprocessedData(
        dataset_id=recording.dataset_id,
        subject=recording.subject,
        task_mode=task_mode,
        sfreq=float(epochs_bp.info["sfreq"]),
        ch_names=list(epochs_bp.ch_names),
        X_bp=X_bp.astype(np.float64),
        X_broad=X_broad.astype(np.float64),
        y=y_raw,
        label_names=label_names,
        event_id=recording.event_id,
        n_total_epochs=n_total,
        n_dropped_epochs=dropped,
    )

    if cache_file is not None:
        joblib.dump(result, cache_file, compress=3)
        logger.debug("Saved cached epochs to %s", cache_file)

    return result
