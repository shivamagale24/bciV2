# BCI Model Evaluation Report (`docs/MODEL_REPORT.md`)

All results below were produced from real training and cross-validation runs on the downloaded NEMAR `nm000141` (`v1.0.2`) motor-execution EEG dataset (`bci/reports/metrics.json`). No metrics are fabricated or extrapolated.

## 1. Experimental Setup

- **Dataset**: NEMAR `nm000141` (`v1.0.2`) — Motor execution dataset from Wairagkar et al. (2018) (*voluntary finger tapping: left tap, right tap, rest*).
- **Subjects Used**: 5 (`sub-1`, `sub-2`, `sub-3`, `sub-4`, `sub-5`).
- **Task Formulation**: 3-class classification (`left_tap`, `right_tap`, `rest`), chance accuracy = `0.3333` (`33.33%`).
- **Preprocessing (`bci/configs/default.yaml`)**:
  - Resampled from `1024 Hz` to `256 Hz` across `19` 10-20 EEG channels.
  - Epoched `[-1.0, +0.5] s` around movement onset.
  - Band-pass filtered `8.0–30.0 Hz` (MNE zero-phase FIR) for sensorimotor mu/beta rhythms; broadband preserved separately for full-spectrum Welch PSD.
  - Artifact rejection (`150 µV` peak-to-peak threshold) retained `386` clean epochs out of `585` total trials (`sub-1`: 78/120, `sub-2`: 21/105, `sub-3`: 116/120, `sub-4`: 57/120, `sub-5`: 114/120).
- **Features (`171` total per epoch)**:
  - `76` statistical time-domain features (`mean`, `std`, `variance`, `rms` × `19` channels on `8–30 Hz` epochs).
  - `95` Welch PSD log-bandpower features (`delta`, `theta`, `alpha_mu`, `beta`, `gamma` × `19` channels on broadband epochs).
- **Pipelines**: Each classifier runs inside a scikit-learn `Pipeline` with `StandardScaler`.

## 2. Cross-Subject Evaluation (`GroupKFold`, 5 splits grouped by subject)

Models are trained on 4 subjects and evaluated on the held-out subject (`N = 386` epochs total).

| Model | Accuracy | Precision (Macro) | Recall (Macro) | F1-Score (Macro) |
|---|---:|---:|---:|---:|
| **RandomForest** *(selected)* | **0.3964** | **0.3987** | **0.3955** | **0.3967** |
| LogisticRegression | 0.3756 | 0.3795 | 0.3736 | 0.3715 |
| SVM_RBF | 0.3627 | 0.3582 | 0.3604 | 0.3568 |
| KNN | 0.3446 | 0.3572 | 0.3438 | 0.3442 |
| DecisionTree | 0.3394 | 0.3415 | 0.3409 | 0.3387 |

### Selected Model (`RandomForest`) Cross-Subject Confusion Matrix

Rows = True label (`left_tap`, `right_tap`, `rest`), Columns = Predicted label:

| True \ Pred | `left_tap` | `right_tap` | `rest` |
|---|---:|---:|---:|
| **`left_tap`** | 40 | 52 | 32 |
| **`right_tap`** | 52 | 54 | 28 |
| **`rest`** | 29 | 40 | 59 |

## 3. Within-Subject Evaluation (`StratifiedKFold`, 5 folds per subject)

Evaluated independently within each subject and averaged across the 5 subjects:

| Model | Mean Accuracy (± std) | Mean Precision (Macro) | Mean Recall (Macro) | Mean F1 (Macro ± std) |
|---|---:|---:|---:|---:|
| **LogisticRegression** | **0.4325 ± 0.0595** | **0.4503** | **0.4103** | **0.4157 ± 0.0499** |
| SVM_RBF | 0.4303 ± 0.1032 | 0.3249 | 0.3659 | 0.3292 ± 0.0719 |
| RandomForest | 0.4156 ± 0.1090 | 0.3477 | 0.3677 | 0.3510 ± 0.1134 |
| DecisionTree | 0.3761 ± 0.0662 | 0.3419 | 0.3453 | 0.3422 ± 0.0707 |
| KNN | 0.3738 ± 0.0807 | 0.3234 | 0.3350 | 0.3223 ± 0.0923 |

Per-subject `LogisticRegression` within-subject accuracy ranged from `0.3621` (`sub-3`, 116 epochs) to `0.5385` (`sub-1`, 78 epochs).

## 4. Honest Interpretation & Limitations

- Performance is modestly above 3-class chance (`33.33%`) — `39.64%` cross-subject (`RandomForest`) and `43.25%` mean within-subject (`LogisticRegression`) — which is expected for 19-channel non-invasive dry/ring EEG motor execution without subject-specific spatial filters (CSP/FBCSP) or deep temporal architectures.
- Inter-subject variability and aggressive `150 µV` epoch rejection (which dropped 84/105 trials on `sub-2`) limit cross-subject generalization.
- Evaluation plots are saved in `bci/reports/model_comparison.png` and `bci/reports/confusion_matrix.png`, and machine-readable metrics in `bci/reports/metrics.json`.
