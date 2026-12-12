"""Offline EEG prediction interface used by CLI and FastAPI backend."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import mne
import numpy as np

from bci.src.features import extract_features
from bci.src.loader import (
    LABEL_TO_ID_2CLASS,
    LABEL_TO_ID_3CLASS,
    LoadedRecording,
    UnsupportedEEGInputError,
    load_bids_recording,
    load_raw_file,
    resolve_bids_path,
)
from bci.src.preprocess import load_bci_config, load_cached_preprocessed, preprocess_recording

logger = logging.getLogger("bci.predict")


@lru_cache(maxsize=2)
def load_model_artifact(model_path: str) -> dict[str, Any]:
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"Trained BCI model artifact not found at '{path}'. Run `make train` first.")
    return joblib.load(path)


def _predict_from_preprocessed(
    prep,
    artifact: dict[str, Any],
    epoch_index: int | None = None,
) -> dict[str, Any]:
    config = artifact.get("config", {})
    feat_cfg = config.get("features", {})
    X_feat, _ = extract_features(
        prep.X_bp,
        prep.X_broad,
        sfreq=prep.sfreq,
        ch_names=prep.ch_names,
        feature_cfg=feat_cfg,
    )

    if epoch_index is not None:
        if epoch_index < 0 or epoch_index >= len(X_feat):
            raise UnsupportedEEGInputError(
                f"Epoch index {epoch_index} out of range (valid: 0..{len(X_feat) - 1})."
            )
        X_eval = X_feat[epoch_index : epoch_index + 1]
    else:
        X_eval = X_feat

    pipeline = artifact["pipeline"]
    id_to_label: dict[int, str] = {int(k): v for k, v in artifact["id_to_label"].items()}
    classes = [int(c) for c in pipeline.classes_]

    if hasattr(pipeline, "predict_proba"):
        probs = pipeline.predict_proba(X_eval)
        mean_probs = np.mean(probs, axis=0)
    else:
        preds = pipeline.predict(X_eval)
        mean_probs = np.array([np.mean(preds == c) for c in classes], dtype=float)

    best_idx = int(np.argmax(mean_probs))
    best_class_id = classes[best_idx]
    predicted_label = id_to_label[best_class_id]
    confidence = round(float(mean_probs[best_idx]), 4)

    prob_map = {
        id_to_label[c]: round(float(p), 4)
        for c, p in zip(classes, mean_probs)
    }

    return {
        "label": predicted_label,
        "confidence": confidence,
        "model_name": artifact.get("model_name", "unknown"),
        "epochs_processed": int(len(X_eval)),
        "class_probabilities": prob_map,
        "signal_summary": {
            "subject": prep.subject,
            "sfreq_hz": prep.sfreq,
            "n_channels": len(prep.ch_names),
            "dropped_bad_epochs": prep.n_dropped_epochs,
        },
    }


def _resolve_repo_path(path_val: str | Path) -> Path:
    p = Path(path_val)
    if not p.is_absolute() and not p.exists():
        return (Path(__file__).resolve().parents[2] / p).resolve()
    return p.resolve()


def predict(
    dataset_id: str,
    raw_dir: str | Path = "bci/data/raw",
    cache_dir: str | Path = "bci/data/cache",
    model_path: str | Path = "bci/models/best_model.joblib",
    config_path: str | Path = "bci/configs/default.yaml",
) -> dict[str, Any]:
    """Run offline EEG classification for a subject/run identifier such as 'sub-1_run-0'."""
    resolved_model = _resolve_repo_path(model_path)
    resolved_raw = _resolve_repo_path(raw_dir)
    resolved_cache = _resolve_repo_path(cache_dir)
    resolved_cfg = _resolve_repo_path(config_path)

    artifact = load_model_artifact(str(resolved_model))
    config = artifact.get("config") or load_bci_config(resolved_cfg)
    task_mode = artifact.get("task_mode", config.get("dataset", {}).get("task_mode", "3class"))

    bids_path, canonical_id, epoch_idx = resolve_bids_path(dataset_id, resolved_raw)
    prep = load_cached_preprocessed(canonical_id, config=config, cache_dir=resolved_cache)
    if prep is None:
        recording = load_bids_recording(bids_path, task_mode=task_mode, epoch_index=epoch_idx)
        prep = preprocess_recording(recording, config=config, cache_dir=resolved_cache, use_cache=True)
    return _predict_from_preprocessed(prep, artifact, epoch_index=epoch_idx)


def predict_from_file(
    file_path: str | Path,
    model_path: str | Path = "bci/models/best_model.joblib",
    config_path: str | Path = "bci/configs/default.yaml",
) -> dict[str, Any]:
    """Validate and classify an arbitrary supported EEG file (.bdf/.edf/.set/.vhdr/.fif)."""
    raw = load_raw_file(file_path)
    artifact = load_model_artifact(str(Path(model_path).resolve()))
    config = artifact.get("config") or load_bci_config(config_path)
    task_mode = artifact.get("task_mode", "3class")
    canonical_ids = LABEL_TO_ID_3CLASS if task_mode == "3class" else LABEL_TO_ID_2CLASS

    events, ann_id = mne.events_from_annotations(raw, verbose="ERROR")
    if len(events) == 0:
        # Fixed-length synthetic window fallback if standalone file has no annotations
        events = mne.make_fixed_length_events(raw, id=0, duration=2.0)
        event_id = {"left_tap": 0}
    else:
        first_label = next(iter(canonical_ids.keys()))
        event_id = {first_label: int(events[0, 2])}

    rec = LoadedRecording(
        dataset_id=Path(file_path).stem,
        subject=Path(file_path).stem,
        session=None,
        task=None,
        run="0",
        raw=raw,
        events=events,
        event_id=event_id,
    )
    prep = preprocess_recording(rec, config=config, cache_dir=None, use_cache=False)
    return _predict_from_preprocessed(prep, artifact)
