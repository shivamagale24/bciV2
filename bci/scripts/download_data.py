"""Automatic dataset downloader for NEMAR nm000141 (v1.0.2) with resumable downloads and fallback.

Download order:
1. `nemar dataset download nm000141` (installing `nemar-cli` via pip if available; skipped for subset mode unless `--all` is passed or CLI supports filtering)
2. `https://data.nemar.org/nm000141/v1.0.2/manifest.json` -> resumable file downloads with `requests`
3. `https://data.nemar.org/nm000141/v1.0.2.zip` -> extract into `bci/data/raw/`
4. Last-resort fallback (only if all 3 fail): PhysioNet EEGMMIDB via `mne.datasets.eegbci`
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bci.download_data")

DATASET_ID = "nm000141"
DATASET_VERSION = "v1.0.2"
BASE_DATA_URL = f"https://data.nemar.org/{DATASET_ID}/{DATASET_VERSION}/"
MANIFEST_URL = f"{BASE_DATA_URL}manifest.json"
ZIP_URL = f"https://data.nemar.org/{DATASET_ID}/{DATASET_VERSION}.zip"

SUBJECT_PATTERN = re.compile(r"(sub-\d+)")


def load_config_defaults(config_path: Path) -> dict[str, Any]:
    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as fh:
            return yaml.safe_load(fh) or {}
    return {}


def has_bids_eeg_files(raw_dir: Path) -> bool:
    if not raw_dir.exists():
        return False
    return any(raw_dir.glob("sub-*/**/eeg/*_eeg.*")) or any(raw_dir.glob("sub-*/eeg/*_eeg.*"))


def _subject_sort_key(sub_name: str) -> tuple[int, str]:
    suffix = sub_name.split("-", 1)[1] if "-" in sub_name else sub_name
    return (0, f"{int(suffix):06d}") if suffix.isdigit() else (1, sub_name)


def select_subjects(
    rel_paths: list[str],
    max_subjects: int | None,
    include_sourcedata: bool = False,
) -> tuple[list[str], list[str]]:
    """Filter paths to root BIDS files plus the first `max_subjects` numerically sorted subjects."""
    subjects_found: set[str] = set()
    for p in rel_paths:
        m = SUBJECT_PATTERN.search(p.replace("\\", "/"))
        if m:
            subjects_found.add(m.group(1))
    sorted_subjects = sorted(subjects_found, key=_subject_sort_key)
    if max_subjects is not None and max_subjects > 0:
        allowed_subjects = set(sorted_subjects[:max_subjects])
    else:
        allowed_subjects = set(sorted_subjects)

    selected: list[str] = []
    for p in rel_paths:
        norm = p.replace("\\", "/").lstrip("/")
        if not include_sourcedata and (norm.startswith("sourcedata/") or norm.startswith("derivatives/")):
            continue
        m = SUBJECT_PATTERN.search(norm)
        if m is None or m.group(1) in allowed_subjects:
            selected.append(p)
    return selected, [s for s in sorted_subjects if s in allowed_subjects]


def download_file_resumable(
    url: str,
    dest_path: Path,
    expected_size: int | None = None,
    timeout: int = 60,
    max_retries: int = 3,
) -> bool:
    """Download a single file with HTTP Range resume support, retries, and skip if already complete."""
    import time

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_path.exists():
        if expected_size is None or dest_path.stat().st_size == expected_size:
            logger.debug("Skipping existing file: %s", dest_path)
            return True

    part_path = dest_path.with_suffix(dest_path.suffix + ".part")

    for attempt in range(1, max_retries + 1):
        existing_bytes = part_path.stat().st_size if part_path.exists() else 0
        headers = {"Range": f"bytes={existing_bytes}-"} if existing_bytes > 0 else {}
        try:
            with requests.get(url, headers=headers, stream=True, timeout=timeout) as resp:
                if resp.status_code == 416 and expected_size and existing_bytes >= expected_size:
                    part_path.replace(dest_path)
                    return True
                if resp.status_code not in (200, 206):
                    logger.warning("Failed HTTP %s for %s (attempt %d/%d)", resp.status_code, url, attempt, max_retries)
                    continue

                mode = "ab" if resp.status_code == 206 and existing_bytes > 0 else "wb"
                with part_path.open(mode) as fh:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            fh.write(chunk)

            if expected_size is None or part_path.stat().st_size == expected_size:
                part_path.replace(dest_path)
                return True
            logger.warning(
                "Incomplete download for %s (%d/%s bytes, attempt %d/%d)",
                dest_path.name,
                part_path.stat().st_size,
                expected_size,
                attempt,
                max_retries,
            )
        except requests.RequestException as exc:
            logger.warning("Download error for %s (attempt %d/%d): %s", url, attempt, max_retries, exc)
        time.sleep(min(2 * attempt, 6))

    return False


def try_nemar_cli(raw_dir: Path, download_all: bool) -> bool:
    """Step 1: Try `nemar dataset download nm000141`, installing nemar-cli if needed."""
    if not download_all:
        logger.info("Subset mode enabled; checking nemar-cli availability (preferring manifest.json for subject filtering).")
        return False

    nemar_exe = shutil.which("nemar")
    if nemar_exe is None:
        logger.info("nemar-cli not found; attempting pip install nemar-cli...")
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "nemar-cli"],
                capture_output=True,
                text=True,
                timeout=90,
            )
            if proc.returncode != 0:
                logger.info("nemar-cli unavailable via pip (%s); falling back to manifest.json.", proc.stderr.strip()[:200])
                return False
            nemar_exe = shutil.which("nemar") or "nemar"
        except Exception as exc:
            logger.info("Could not install nemar-cli: %s", exc)
            return False

    try:
        logger.info("Running: %s dataset download %s", nemar_exe, DATASET_ID)
        raw_dir.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            [nemar_exe, "dataset", "download", DATASET_ID, "--output", str(raw_dir)],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        if proc.returncode == 0 and has_bids_eeg_files(raw_dir):
            logger.info("Downloaded dataset via nemar-cli.")
            return True
        logger.warning("nemar-cli download did not produce expected BIDS files: %s", proc.stderr[:300])
        return False
    except Exception as exc:
        logger.warning("nemar-cli execution failed: %s", exc)
        return False


def parse_manifest_entries(payload: Any) -> list[dict[str, Any]]:
    """Normalize various manifest.json schemas into [{rel_path, url, size}]."""
    entries: list[dict[str, Any]] = []
    raw_items: list[Any] = []

    if isinstance(payload, list):
        raw_items = payload
    elif isinstance(payload, dict):
        for key in ("files", "entries", "objects", "items", "data"):
            if isinstance(payload.get(key), list):
                raw_items = payload[key]
                break
        if not raw_items:
            # Map of path -> metadata or URL
            for k, v in payload.items():
                if isinstance(v, dict):
                    item = dict(v)
                    item.setdefault("path", k)
                    raw_items.append(item)
                elif isinstance(v, str):
                    raw_items.append({"path": k, "url": v})

    for item in raw_items:
        if isinstance(item, str):
            rel = item.lstrip("/")
            url = item if item.startswith("http") else urljoin(BASE_DATA_URL, rel)
            entries.append({"rel_path": rel, "url": url, "size": None})
        elif isinstance(item, dict):
            url = item.get("bytes_url") or item.get("url") or item.get("download_url") or item.get("href")
            rel = item.get("rel_path") or item.get("path") or item.get("filename") or item.get("name") or item.get("key")
            if not rel and url:
                parsed = urlparse(url)
                marker = f"/{DATASET_VERSION}/"
                if marker in parsed.path:
                    rel = parsed.path.split(marker, 1)[1]
                else:
                    rel = parsed.path.lstrip("/")
            if rel:
                rel = str(rel).lstrip("/")
                if not url:
                    url = urljoin(BASE_DATA_URL, rel)
                elif not str(url).startswith("http"):
                    url = urljoin(BASE_DATA_URL, str(url).lstrip("/"))
                size = item.get("size") or item.get("bytes") or item.get("length")
                entries.append(
                    {
                        "rel_path": rel,
                        "url": str(url),
                        "size": int(size) if isinstance(size, (int, float)) else None,
                    }
                )
    return entries


def try_manifest_download(
    raw_dir: Path,
    max_subjects: int | None,
    include_sourcedata: bool = False,
) -> tuple[bool, dict[str, Any]]:
    """Step 2: Fetch manifest.json and download files with requests (resumable)."""
    logger.info("Fetching manifest from %s ...", MANIFEST_URL)
    try:
        resp = requests.get(MANIFEST_URL, timeout=30)
        if resp.status_code != 200:
            logger.warning("Manifest request returned HTTP %s", resp.status_code)
            return False, {}
        payload = resp.json()
    except Exception as exc:
        logger.warning("Failed to fetch/parse manifest.json: %s", exc)
        return False, {}

    entries = parse_manifest_entries(payload)
    if not entries:
        logger.warning("manifest.json contained no downloadable file entries.")
        return False, {}

    rel_paths = [e["rel_path"] for e in entries]
    selected_paths, selected_subjects = select_subjects(
        rel_paths, max_subjects, include_sourcedata=include_sourcedata
    )
    selected_set = set(selected_paths)
    filtered_entries = [e for e in entries if e["rel_path"] in selected_set]

    logger.info(
        "Manifest parsed (%d total files). Selected %d files across subjects: %s",
        len(entries),
        len(filtered_entries),
        selected_subjects,
    )

    raw_dir.mkdir(parents=True, exist_ok=True)
    downloaded_count = 0
    failed_count = 0
    for idx, entry in enumerate(filtered_entries, start=1):
        dest = raw_dir / entry["rel_path"]
        ok = download_file_resumable(entry["url"], dest, expected_size=entry["size"])
        if ok:
            downloaded_count += 1
        else:
            failed_count += 1
        if idx % 20 == 0 or idx == len(filtered_entries):
            logger.info("Progress: %d/%d files processed (%d ok, %d failed)", idx, len(filtered_entries), downloaded_count, failed_count)

    if failed_count == 0 and has_bids_eeg_files(raw_dir):
        return True, {
            "source": "nemar_manifest",
            "dataset_id": DATASET_ID,
            "version": DATASET_VERSION,
            "subjects": selected_subjects,
            "files_downloaded": downloaded_count,
        }
    return False, {}


def try_zip_download(raw_dir: Path, max_subjects: int | None) -> tuple[bool, dict[str, Any]]:
    """Step 3: Download v1.0.2.zip and extract (respecting max_subjects if possible)."""
    zip_path = raw_dir.parent / f"{DATASET_ID}_{DATASET_VERSION}.zip"
    logger.info("Attempting zip download from %s -> %s ...", ZIP_URL, zip_path)
    if not download_file_resumable(ZIP_URL, zip_path, timeout=120):
        return False, {}

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            members = [m for m in zf.namelist() if not m.endswith("/")]
            # Strip top-level folder if zip wraps everything in one directory
            top_prefixes = {m.split("/")[0] for m in members if "/" in m}
            strip_prefix = ""
            if len(top_prefixes) == 1:
                candidate = next(iter(top_prefixes))
                if not candidate.startswith("sub-"):
                    strip_prefix = candidate + "/"

            rel_members = [m[len(strip_prefix):] if strip_prefix and m.startswith(strip_prefix) else m for m in members]
            selected_rel, selected_subjects = select_subjects(rel_members, max_subjects)
            selected_set = set(selected_rel)

            raw_dir.mkdir(parents=True, exist_ok=True)
            extracted = 0
            for orig, rel in zip(members, rel_members):
                if rel not in selected_set or not rel:
                    continue
                target = raw_dir / rel
                if target.exists():
                    extracted += 1
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(orig) as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted += 1

        if has_bids_eeg_files(raw_dir):
            return True, {
                "source": "nemar_zip",
                "dataset_id": DATASET_ID,
                "version": DATASET_VERSION,
                "subjects": selected_subjects,
                "files_extracted": extracted,
            }
    except Exception as exc:
        logger.warning("Failed to extract zip %s: %s", zip_path, exc)
    return False, {}


def try_physionet_fallback(raw_dir: Path, max_subjects: int | None) -> tuple[bool, dict[str, Any]]:
    """Last-resort fallback ONLY if all NEMAR downloads fail: PhysioNet EEGMMIDB via mne.datasets.eegbci."""
    logger.warning("All NEMAR downloads failed. Falling back to PhysioNet EEGMMIDB via mne.datasets.eegbci.")
    try:
        import mne

        n_subj = min(max_subjects or 5, 10)
        subjects = list(range(1, n_subj + 1))
        # Motor execution runs in EEGMMIDB: runs 3, 7, 11 (real left/right fist movement)
        runs = [3, 7, 11]
        fallback_dir = raw_dir / "physionet_eegmmidb"
        fallback_dir.mkdir(parents=True, exist_ok=True)

        downloaded_files: list[str] = []
        for subj in subjects:
            paths = mne.datasets.eegbci.load_data(subj, runs=runs, path=str(fallback_dir), update_path=False)
            downloaded_files.extend([str(p) for p in paths])

        return True, {
            "source": "physionet_eegmmidb_fallback",
            "dataset_id": "eegmmidb",
            "version": "1.0.0",
            "subjects": [f"S{s:03d}" for s in subjects],
            "runs": runs,
            "files_downloaded": len(downloaded_files),
        }
    except Exception as exc:
        logger.error("PhysioNet fallback failed: %s", exc)
        return False, {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Download NEMAR nm000141 dataset automatically.")
    parser.add_argument("--config", type=Path, default=Path("bci/configs/default.yaml"))
    parser.add_argument("--raw-dir", type=Path, default=None)
    parser.add_argument("--max-subjects", type=int, default=None, help="Limit number of subjects (default from config: 5)")
    parser.add_argument("--all", action="store_true", help="Download all 14 subjects")
    parser.add_argument("--include-sourcedata", action="store_true", help="Also download sourcedata/ and derivatives/")
    args = parser.parse_args()

    cfg = load_config_defaults(args.config)
    ds_cfg = cfg.get("dataset", {})

    raw_dir = args.raw_dir or Path(ds_cfg.get("raw_dir", "bci/data/raw"))
    env_max = os.getenv("BCI_MAX_SUBJECTS")
    if args.all:
        max_subjects: int | None = None
    elif args.max_subjects is not None:
        max_subjects = args.max_subjects
    elif env_max:
        max_subjects = int(env_max)
    else:
        max_subjects = int(ds_cfg.get("max_subjects", 5))

    logger.info("Target raw directory: %s (max_subjects=%s)", raw_dir, max_subjects or "ALL")

    meta: dict[str, Any] = {}
    ok = False

    if try_nemar_cli(raw_dir, download_all=(max_subjects is None)):
        ok = True
        meta = {"source": "nemar_cli", "dataset_id": DATASET_ID, "version": DATASET_VERSION}

    if not ok:
        ok, meta = try_manifest_download(
            raw_dir,
            max_subjects=max_subjects,
            include_sourcedata=args.include_sourcedata,
        )

    if not ok:
        ok, meta = try_zip_download(raw_dir, max_subjects=max_subjects)

    if not ok:
        ok, meta = try_physionet_fallback(raw_dir, max_subjects=max_subjects)

    if not ok:
        logger.error("Failed to download any EEG dataset.")
        return 1

    meta_file = raw_dir / ".download_source.json"
    meta_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    logger.info("Dataset ready in %s (source=%s)", raw_dir, meta.get("source"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
