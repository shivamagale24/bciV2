"""EEG feature extraction: statistical time-domain features, Welch band powers, and optional CSP."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.signal import welch

DEFAULT_BANDS: dict[str, tuple[float, float]] = {
    "delta": (0.5, 4.0),
    "theta": (4.0, 8.0),
    "alpha_mu": (8.0, 13.0),
    "beta": (13.0, 30.0),
    "gamma": (30.0, 45.0),
}


def compute_band_powers_welch(
    X: np.ndarray,
    sfreq: float,
    bands: dict[str, list[float] | tuple[float, float]] | None = None,
    nperseg: int = 256,
) -> tuple[np.ndarray, list[str]]:
    """Compute log-bandpower per channel and band using Welch's PSD method.

    Args:
        X: array of shape (n_epochs, n_channels, n_times)
        sfreq: sampling rate in Hz
        bands: dict mapping band name -> (low_hz, high_hz)
    Returns:
        (features_array of shape (n_epochs, n_channels * n_bands), band_keys)
    """
    band_map = bands or DEFAULT_BANDS
    n_epochs, n_channels, n_times = X.shape
    seg_len = min(int(nperseg), n_times)

    freqs, psd = welch(X, fs=sfreq, nperseg=seg_len, axis=-1)
    band_names = list(band_map.keys())
    feats = np.zeros((n_epochs, n_channels, len(band_names)), dtype=np.float64)

    for b_idx, b_name in enumerate(band_names):
        low, high = float(band_map[b_name][0]), float(band_map[b_name][1])
        mask = (freqs >= low) & (freqs <= high)
        if not np.any(mask):
            continue
        # Integrate PSD over frequency bins using trapezoid rule, add epsilon before log
        bp = np.trapezoid(psd[:, :, mask], freqs[mask], axis=-1)
        feats[:, :, b_idx] = np.log1p(np.maximum(bp * 1e12, 0.0))

    return feats.reshape(n_epochs, n_channels * len(band_names)), band_names


def extract_features(
    X_bp: np.ndarray,
    X_broad: np.ndarray,
    sfreq: float,
    ch_names: list[str],
    feature_cfg: dict[str, Any] | None = None,
) -> tuple[np.ndarray, list[str]]:
    """Extract statistical + spectral features with explicit ordered feature names.

    Statistical features (mean, std, variance, rms) are computed on 8-30 Hz band-passed epochs (X_bp).
    Band power features (delta, theta, alpha_mu, beta, gamma) are computed via Welch PSD on X_broad.
    """
    if X_bp.ndim != 3 or X_broad.ndim != 3:
        raise ValueError("X_bp and X_broad must be 3D arrays of shape (n_epochs, n_channels, n_times).")
    if X_bp.shape[0] != X_broad.shape[0] or X_bp.shape[1] != X_broad.shape[1]:
        raise ValueError("X_bp and X_broad must have matching epoch and channel counts.")

    cfg = feature_cfg or {}
    include_stats = bool(cfg.get("include_time_stats", True))
    include_bp = bool(cfg.get("include_band_power", True))
    bands = cfg.get("bands", DEFAULT_BANDS)
    nperseg = int(cfg.get("welch_nperseg", 256))

    feature_blocks: list[np.ndarray] = []
    feature_names: list[str] = []

    if include_stats:
        # Scale microvolts for numerical conditioning while keeping exact relative statistics
        X_uv = X_bp * 1e6
        mean_val = np.mean(X_uv, axis=-1)
        std_val = np.std(X_uv, axis=-1)
        var_val = np.var(X_uv, axis=-1)
        rms_val = np.sqrt(np.mean(X_uv ** 2, axis=-1))

        stat_stack = np.stack([mean_val, std_val, var_val, rms_val], axis=-1)
        feature_blocks.append(stat_stack.reshape(X_bp.shape[0], -1))
        for ch in ch_names:
            for stat_name in ("mean", "std", "variance", "rms"):
                feature_names.append(f"{ch}_{stat_name}")

    if include_bp:
        bp_feats, band_names = compute_band_powers_welch(
            X_broad,
            sfreq=sfreq,
            bands=bands,
            nperseg=nperseg,
        )
        feature_blocks.append(bp_feats)
        for ch in ch_names:
            for b_name in band_names:
                feature_names.append(f"{ch}_bandpower_{b_name}")

    if not feature_blocks:
        raise ValueError("At least one feature group (time_stats or band_power) must be enabled.")

    X_features = np.hstack(feature_blocks)
    X_features = np.nan_to_num(X_features, nan=0.0, posinf=0.0, neginf=0.0)
    return X_features, feature_names
