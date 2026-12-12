"""EEG BIDS dataset loader and validation utilities using MNE-BIDS."""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mne
import pandas as pd
from mne_bids import BIDSPath, find_matching_paths, read_raw_bids

logger = logging.getLogger("bci.loader")

SUPPORTED_EEG_EXTENSIONS = {".bdf", ".edf", ".set", ".vhdr", ".fif"}

# Verified against NEMAR nm000141 v1.0.2 BIDS events.tsv (`trial_type` column)
TRIAL_TYPE_TO_LABEL_3CLASS = {
    "left_hand": "left_tap",
    "right_hand": "right_tap",
    "rest": "rest",
}

TRIAL_TYPE_TO_LABEL_2CLASS = {
    "left_hand": "left_tap",
    "right_hand": "right_tap",
}

LABEL_TO_ID_3CLASS = {
    "left_tap": 0,
    "right_tap": 1,
    "rest": 2,
}

LABEL_TO_ID_2CLASS = {
    "left_tap": 0,
    "right_tap": 1,
}

DATASET_ID_RE = re.compile(r"^sub-0*(\d+)_run-0*(\d+)(?:_epoch-(\d+))?$", re.IGNORECASE)
FULL_BIDS_RE = re.compile(r"^sub-0*(\d+)(?:_ses-[^_]+)?(?:_task-[^_]+)?_run-0*(\d+)$", re.IGNORECASE)


class UnsupportedEEGInputError(ValueError):
    """Raised when an unsupported, malformed, or missing EEG input is supplied."""


@dataclass
class LoadedRecording:
    dataset_id: str
    subject: str
    session: str | None
    task: str | None
    run: str
    raw: mne.io.BaseRaw
    events: Any
    event_id: dict[str, int]
    epoch_index: int | None = None


def load_raw_file(file_path: str | Path) -> mne.io.BaseRaw:
    """Load an individual EEG file if its format is supported, else raise UnsupportedEEGInputError."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise UnsupportedEEGInputError(f"EEG file does not exist: {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EEG_EXTENSIONS:
        raise UnsupportedEEGInputError(
            f"Unsupported EEG file format '{ext}'. Supported formats: {sorted(SUPPORTED_EEG_EXTENSIONS)}"
        )

    try:
        if ext == ".bdf":
            return mne.io.read_raw_bdf(path, preload=True, verbose="ERROR")
        if ext == ".edf":
            return mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
        if ext == ".set":
            return mne.io.read_raw_eeglab(path, preload=True, verbose="ERROR")
        if ext == ".vhdr":
            return mne.io.read_raw_brainvision(path, preload=True, verbose="ERROR")
        if ext == ".fif":
            return mne.io.read_raw_fif(path, preload=True, verbose="ERROR")
    except Exception as exc:
        raise UnsupportedEEGInputError(f"Failed to parse EEG file '{path.name}': {exc}") from exc

    raise UnsupportedEEGInputError(f"Unsupported EEG file format '{ext}'.")


def _subject_sort_key(sub: str) -> tuple[int, str]:
    return (0, f"{int(sub):06d}") if sub.isdigit() else (1, sub)


def discover_bids_recordings(raw_dir: str | Path) -> list[BIDSPath]:
    """Discover all BIDS EEG recordings in `raw_dir`, sorted numerically by subject and run."""
    root = Path(raw_dir)
    if not root.exists():
        return []

    paths = find_matching_paths(root, datatypes="eeg", suffixes="eeg", extensions=[".bdf", ".edf", ".set", ".vhdr", ".fif"])
    paths.sort(key=lambda bp: (_subject_sort_key(bp.subject or "0"), _subject_sort_key(bp.run or "0")))
    return paths


def list_available_datasets(raw_dir: str | Path) -> list[dict[str, Any]]:
    """Return available subject/run identifiers for UI selection and validation."""
    bids_paths = discover_bids_recordings(raw_dir)
    options: list[dict[str, Any]] = []
    for bp in bids_paths:
        sub = bp.subject or "1"
        run = bp.run or "0"
        options.append(
            {
                "dataset_id": f"sub-{sub}_run-{run}",
                "subject": f"sub-{sub}",
                "run": f"run-{run}",
                "task": bp.task,
                "source": "nemar-nm000141",
            }
        )
    return options


def resolve_bids_path(dataset_id: str, raw_dir: str | Path) -> tuple[BIDSPath, str, int | None]:
    """Resolve a dataset_id like 'sub-1_run-0' or 'sub-01_run-0' to a BIDSPath."""
    if not dataset_id or not isinstance(dataset_id, str):
        raise UnsupportedEEGInputError("dataset_id must be a non-empty string.")

    cleaned = dataset_id.strip()
    epoch_idx: int | None = None
    m = DATASET_ID_RE.match(cleaned)
    if m:
        sub_num, run_num, ep = m.group(1), m.group(2), m.group(3)
        epoch_idx = int(ep) if ep is not None else None
    else:
        m2 = FULL_BIDS_RE.match(cleaned)
        if not m2:
            raise UnsupportedEEGInputError(
                f"Unsupported dataset_id '{dataset_id}'. Expected format like 'sub-1_run-0' (or 'sub-01_run-0')."
            )
        sub_num, run_num = m2.group(1), m2.group(2)

    bids_paths = discover_bids_recordings(raw_dir)
    if not bids_paths:
        raise UnsupportedEEGInputError(f"No BIDS EEG recordings found under '{raw_dir}'. Run dataset download first.")

    for bp in bids_paths:
        bp_sub = (bp.subject or "").lstrip("0") or "0"
        bp_run = (bp.run or "0").lstrip("0") or "0"
        if bp_sub == (sub_num.lstrip("0") or "0") and bp_run == (run_num.lstrip("0") or "0"):
            canonical_id = f"sub-{bp.subject}_run-{bp.run or '0'}"
            return bp, canonical_id, epoch_idx

    available = [f"sub-{bp.subject}_run-{bp.run or '0'}" for bp in bids_paths]
    raise UnsupportedEEGInputError(
        f"Dataset '{dataset_id}' was not found. Available datasets: {available}"
    )


def load_bids_recording(
    bids_path: BIDSPath,
    task_mode: str = "3class",
    epoch_index: int | None = None,
) -> LoadedRecording:
    """Load a single BIDS recording with MNE-BIDS and extract mapped motor-execution events."""
    raw = read_raw_bids(bids_path=bids_path, verbose="ERROR")
    raw.load_data()

    mapping = TRIAL_TYPE_TO_LABEL_3CLASS if task_mode == "3class" else TRIAL_TYPE_TO_LABEL_2CLASS
    canonical_ids = LABEL_TO_ID_3CLASS if task_mode == "3class" else LABEL_TO_ID_2CLASS

    # Read events from annotations attached by mne-bids, falling back to events.tsv if needed
    events_from_ann, ann_event_id = mne.events_from_annotations(raw, verbose="ERROR")
    filtered_events = []
    used_event_id: dict[str, int] = {}

    # Map annotation descriptions (e.g. 'right_hand') to canonical label & id
    inv_ann = {code: desc for desc, code in ann_event_id.items()}
    for row in events_from_ann:
        desc = inv_ann.get(int(row[2]), "")
        # Some BIDS exports prefix descriptions; match exact or suffix
        matched_key = None
        for raw_key in mapping:
            if desc == raw_key or desc.endswith(f"/{raw_key}"):
                matched_key = raw_key
                break
        if matched_key is not None:
            canon_label = mapping[matched_key]
            canon_code = canonical_ids[canon_label]
            used_event_id[canon_label] = canon_code
            filtered_events.append([int(row[0]), int(row[1]), canon_code])

    if not filtered_events:
        # Fallback: inspect sidecar events.tsv directly
        events_tsv = Path(str(bids_path.fpath)).with_name(
            Path(str(bids_path.fpath)).name.replace("_eeg.bdf", "_events.tsv").replace("_eeg.edf", "_events.tsv")
        )
        if events_tsv.exists():
            df = pd.read_csv(events_tsv, sep="\t")
            sfreq = float(raw.info["sfreq"])
            for _, r in df.iterrows():
                tt = str(r.get("trial_type", "")).strip()
                if tt in mapping:
                    canon_label = mapping[tt]
                    canon_code = canonical_ids[canon_label]
                    sample = int(r["sample"]) if "sample" in r and pd.notna(r["sample"]) else int(round(float(r["onset"]) * sfreq))
                    used_event_id[canon_label] = canon_code
                    filtered_events.append([sample, 0, canon_code])

    if not filtered_events:
        raise UnsupportedEEGInputError(
            f"No valid motor execution events ({list(mapping.keys())}) found in {bids_path.basename}."
        )

    import numpy as np

    events_arr = np.asarray(filtered_events, dtype=int)
    canonical_id = f"sub-{bids_path.subject}_run-{bids_path.run or '0'}"
    return LoadedRecording(
        dataset_id=canonical_id,
        subject=f"sub-{bids_path.subject}",
        session=bids_path.session,
        task=bids_path.task,
        run=bids_path.run or "0",
        raw=raw,
        events=events_arr,
        event_id=dict(sorted(used_event_id.items(), key=lambda kv: kv[1])),
        epoch_index=epoch_index,
    )


def summarize_bids_dataset(raw_dir: str | Path, output_json: str | Path | None = None) -> dict[str, Any]:
    """Verify and summarize the downloaded BIDS dataset from actual files."""
    root = Path(raw_dir)
    bids_paths = discover_bids_recordings(root)
    if not bids_paths:
        raise UnsupportedEEGInputError(f"No BIDS EEG files found in {root}")

    subjects_summary: list[dict[str, Any]] = []
    total_counts: Counter[str] = Counter()
    sfreqs: set[float] = set()
    channel_lists: list[list[str]] = []

    for bp in bids_paths:
        rec = load_bids_recording(bp, task_mode="3class")
        sfreq = float(rec.raw.info["sfreq"])
        sfreqs.add(sfreq)
        ch_names = list(rec.raw.ch_names)
        channel_lists.append(ch_names)

        inv_id = {v: k for k, v in rec.event_id.items()}
        counts = Counter(inv_id[int(e[2])] for e in rec.events)
        total_counts.update(counts)

        subjects_summary.append(
            {
                "dataset_id": rec.dataset_id,
                "subject": rec.subject,
                "session": rec.session,
                "task": rec.task,
                "run": rec.run,
                "sfreq_hz": sfreq,
                "n_channels": len(ch_names),
                "duration_sec": round(float(rec.raw.n_times) / sfreq, 2),
                "n_events": int(len(rec.events)),
                "class_counts": dict(counts),
            }
        )

    summary = {
        "dataset_root": str(root),
        "n_recordings": len(bids_paths),
        "subjects": [s["subject"] for s in subjects_summary],
        "sampling_frequencies_hz": sorted(sfreqs),
        "channel_count": len(channel_lists[0]) if channel_lists else 0,
        "channel_names": channel_lists[0] if channel_lists else [],
        "total_class_counts": dict(total_counts),
        "recordings": subjects_summary,
    }

    if output_json is not None:
        out_path = Path(output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary
