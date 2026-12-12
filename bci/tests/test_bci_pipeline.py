"""Unit and integration tests for the BCI EEG pipeline (including TC07 and TC08)."""

from pathlib import Path
import numpy as np
import pytest

from bci.scripts.download_data import parse_manifest_entries, select_subjects
from bci.src.features import extract_features
from bci.src.loader import (
    UnsupportedEEGInputError,
    discover_bids_recordings,
    list_available_datasets,
    load_bids_recording,
    load_raw_file,
    resolve_bids_path,
)
from bci.src.predict import predict
from bci.src.preprocess import bandpass_scipy_sos, load_bci_config, preprocess_recording


def test_download_helpers_select_subjects():
    paths = [
        "dataset_description.json",
        "sourcedata/Participant1.mat",
        "derivatives/report.html",
        "sub-10/ses-0/eeg/sub-10_eeg.bdf",
        "sub-2/ses-0/eeg/sub-2_eeg.bdf",
        "sub-1/ses-0/eeg/sub-1_eeg.bdf",
    ]
    selected, subjects = select_subjects(paths, max_subjects=2, include_sourcedata=False)
    assert subjects == ["sub-1", "sub-2"]
    assert "dataset_description.json" in selected
    assert "sub-1/ses-0/eeg/sub-1_eeg.bdf" in selected
    assert "sub-2/ses-0/eeg/sub-2_eeg.bdf" in selected
    assert "sub-10/ses-0/eeg/sub-10_eeg.bdf" not in selected
    assert "sourcedata/Participant1.mat" not in selected


def test_parse_manifest_entries():
    payload = [
        {"path": "sub-1/ses-0/eeg/sub-1_eeg.bdf", "size": 1234, "bytes_url": "https://example.org/sub-1.bdf"}
    ]
    entries = parse_manifest_entries(payload)
    assert len(entries) == 1
    assert entries[0]["rel_path"] == "sub-1/ses-0/eeg/sub-1_eeg.bdf"
    assert entries[0]["size"] == 1234


def test_tc07_load_supported_bids_and_bdf_file():
    """TC07: Load supported EEG file -> data is loaded successfully."""
    bids_paths = discover_bids_recordings("bci/data/raw")
    assert len(bids_paths) >= 1

    datasets = list_available_datasets("bci/data/raw")
    assert any(d["dataset_id"] == "sub-1_run-0" for d in datasets)

    bp, canonical_id, _ = resolve_bids_path("sub-1_run-0", "bci/data/raw")
    assert canonical_id == "sub-1_run-0"
    rec = load_bids_recording(bp, task_mode="3class")
    assert rec.raw.info["sfreq"] == 1024.0
    assert len(rec.raw.ch_names) == 19
    assert len(rec.events) == 120

    # Also verify direct load_raw_file on the .bdf file
    raw_direct = load_raw_file(bp.fpath)
    assert len(raw_direct.ch_names) == 19


def test_tc08_reject_unsupported_eeg_file_and_dataset_id(tmp_path: Path):
    """TC08: Submit unsupported file or invalid dataset_id -> error is returned."""
    bad_file = tmp_path / "not_eeg.txt"
    bad_file.write_text("invalid text content", encoding="utf-8")

    with pytest.raises(UnsupportedEEGInputError):
        load_raw_file(bad_file)

    with pytest.raises(UnsupportedEEGInputError):
        load_raw_file(tmp_path / "does_not_exist.bdf")

    with pytest.raises(UnsupportedEEGInputError):
        resolve_bids_path("invalid_dataset.txt", "bci/data/raw")

    with pytest.raises(UnsupportedEEGInputError):
        resolve_bids_path("sub-999_run-0", "bci/data/raw")


def test_bandpass_and_feature_extraction_synthetic():
    """Unit test SciPy bandpass filter and feature extraction on synthetic 19-ch epochs."""
    rng = np.random.default_rng(42)
    sfreq = 256.0
    n_epochs, n_ch, n_times = 6, 19, 385
    X_raw = rng.normal(0, 10e-6, size=(n_epochs, n_ch, n_times))
    X_bp = bandpass_scipy_sos(X_raw, sfreq=sfreq, low_hz=8.0, high_hz=30.0)
    assert X_bp.shape == X_raw.shape
    assert np.isfinite(X_bp).all()

    ch_names = [f"Ch{i+1}" for i in range(n_ch)]
    X_feat, feat_names = extract_features(X_bp, X_raw, sfreq=sfreq, ch_names=ch_names)
    # 19 channels * (4 time stats + 5 band powers) = 171 features
    assert X_feat.shape == (n_epochs, 19 * 9)
    assert len(feat_names) == 19 * 9
    assert np.isfinite(X_feat).all()


def test_preprocess_and_predict_integration():
    """Integration test: preprocess sub-1_run-0 (cached) and run trained model predict()."""
    cfg = load_bci_config("bci/configs/default.yaml")
    bp, _, _ = resolve_bids_path("sub-1_run-0", "bci/data/raw")
    rec = load_bids_recording(bp, task_mode="3class")
    prep = preprocess_recording(rec, config=cfg, cache_dir="bci/data/cache", use_cache=True)
    assert prep.sfreq == 256.0
    assert prep.X_bp.shape[1] == 19
    assert len(prep.y) > 0

    out = predict("sub-1_run-0")
    assert out["label"] in {"left_tap", "right_tap", "rest"}
    assert 0.0 <= out["confidence"] <= 1.0
    assert out["epochs_processed"] > 0
