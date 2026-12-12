# Dataset Documentation (`bci/DATASET.md`)

## Source & Citation

- **Dataset Name**: Motor execution dataset from Wairagkar et al 2018
- **NEMAR Identifier**: `nm000141`
- **Version**: `v1.0.2`
- **DOI**: `10.82901/nemar.nm000141`
- **Original Study DOI**: `10.1371/journal.pone.0193722`
- **Landing Page**: https://nemar.org/dataset/nm000141
- **Files Base URL**: https://data.nemar.org/nm000141/v1.0.2/
- **Licence**: `CC-BY-4.0`
- **Task Nature**: **Motor Execution** (asynchronous voluntary index finger tapping and resting state — **not** motor imagery).

### Required Citation

> Wairagkar, M., Hayashi, Y., & Nasuto, S. J. (2026). Motor execution dataset from Wairagkar et al 2018 (Version v1.0.2) [Data set]. NEMAR. https://doi.org/10.82901/nemar.nm000141

## Verified Metadata (Inspected from BIDS Files)

All values below were programmatically verified from `bci/data/raw/dataset_description.json`, `participants.tsv`, `*_eeg.json`, `*_channels.tsv`, and `*_events.tsv`:

- **Format**: BIDS v1.9.0 (`BioSemi .bdf` EEG files)
- **Subjects in Full Dataset**: 14 (`sub-1` through `sub-14`, healthy naive participants, mean age 26.0)
- **Subjects Downloaded & Used by Default**: First 5 subjects (`sub-1`, `sub-2`, `sub-3`, `sub-4`, `sub-5`) via `make data` (`bci/scripts/download_data.py --max-subjects 5`; `--all` downloads all 14 subjects).
- **Sampling Frequency**: `1024.0 Hz` (resampled to `256.0 Hz` during preprocessing)
- **Channels**: `19` EEG channels (10-20 placement scheme):
  `Fp1, Fp2, F7, F3, Fz, F4, F8, T7, C3, Cz, C4, T8, P7, P3, Pz, P4, P8, O1, O2`
- **Reference / Ground**: `FCz` / `AFz` (Hardware: `Deymed TruScan 32`, Line Frequency: `50.0 Hz`)
- **Pre-applied Processing in Source Dataset**: DC offset removal, `0.5 Hz` high-pass filter, `50 Hz` notch filter, `60 Hz` low-pass filter, EEGLAB Infomax ICA artifact removal, and trial concatenation (`-3` to `+3 s` around movement onset).
- **BIDS Naming Note**: The BIDS filename entity is `task-imagery` (`sub-X_ses-0_task-imagery_run-0_eeg.bdf`) due to MOABB 1.4.3 export metadata, whereas `eeg.json` (`TaskDescription`) and `README.md` confirm the paradigm is **asynchronous voluntary finger tapping (motor execution)**, not motor imagery.

## Event-to-Label Mapping & Verified Class Counts

In `*_events.tsv`, the `trial_type` column stores `left_hand`, `right_hand`, and `rest`:

| BIDS `trial_type` | Canonical Class Label | 3-Class ID | 2-Class ID |
|---|---|---|---|
| `left_hand` | `left_tap` | `0` | `0` |
| `right_hand` | `right_tap` | `1` | `1` |
| `rest` | `rest` | `2` | *(excluded)* |

*(Note: `README.md` lists trigger codes `right_hand=1, rest=2, left_hand=3`, whereas `events.tsv` stores `right_hand` with `value=3`. Therefore, the loader maps strictly on the `trial_type` string rather than numeric trigger `value`.)*

### Verified Counts Across First 5 Subjects (`sub-1` to `sub-5`)

| Dataset ID | Duration (s) | `left_tap` | `right_tap` | `rest` | Total Trials |
|---|---:|---:|---:|---:|---:|
| `sub-1_run-0` | 732.0 | 40 | 40 | 40 | 120 |
| `sub-2_run-0` | 641.0 | 35 | 35 | 35 | 105 |
| `sub-3_run-0` | 732.0 | 40 | 40 | 40 | 120 |
| `sub-4_run-0` | 732.0 | 40 | 40 | 40 | 120 |
| `sub-5_run-0` | 732.0 | 40 | 40 | 40 | 120 |
| **Total (5 subjects)** | **3,569.0** | **195** | **195** | **195** | **585** |
