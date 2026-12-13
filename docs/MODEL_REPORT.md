# BCI Model Evaluation Report (`docs/MODEL_REPORT.md`)

All results below were produced from real training and cross-validation runs across all 14 subjects of the downloaded NEMAR `nm000141` (`v1.0.2`) motor-execution EEG dataset (`bci/reports/metrics.json`). No metrics are fabricated or extrapolated.

## 1. Experimental Setup

- **Dataset**: NEMAR `nm000141` (`v1.0.2`) — Motor execution dataset from Wairagkar et al. (2018) (*voluntary finger tapping: left tap, right tap, rest*).
- **Subjects Used**: All 14 (`sub-1` through `sub-14`).
- **Task Formulation**: 3-class classification (`left_tap`, `right_tap`, `rest`), chance accuracy = `0.3333` (`33.33%`).
- **Preprocessing (`bci/configs/default.yaml`)**:
  - Resampled from `1024 Hz` to `256 Hz` across `19` 10-20 EEG channels.
  - Epoched `[-1.0, +0.5] s` around movement onset.
  - Band-pass filtered `8.0–30.0 Hz` (MNE zero-phase FIR) for sensorimotor mu/beta rhythms; broadband preserved separately for full-spectrum Welch PSD.
  - Artifact rejection (`150 µV` peak-to-peak threshold) retained **`1,190`** clean epochs out of **`1,656`** total trials (`466` dropped across all 14 subjects).
- **Features (`171` total per epoch)**:
  - `76` statistical time-domain features (`mean`, `std`, `variance`, `rms` × `19` channels on `8–30 Hz` epochs).
  - `95` Welch PSD log-bandpower features (`delta`, `theta`, `alpha_mu`, `beta`, `gamma` × `19` channels on broadband epochs).
- **Pipelines**: Each classifier runs inside a scikit-learn `Pipeline` with `StandardScaler`.

## 2. Cross-Subject Evaluation (`GroupKFold`, 5 splits grouped by subject)

Models are trained on held-in subjects and evaluated on held-out subjects (`N = 1,190` epochs across 14 subjects). Final model selection ranks candidates by the combined mean of **Accuracy, Precision (macro), Recall (macro), and F1-score (macro)**: `LogisticRegression` achieved the top composite score (`0.4100`).

| Model | Accuracy | Precision (Macro) | Recall (Macro) | F1-Score (Macro) |
|---|---:|---:|---:|---:|
| **LogisticRegression** *(selected)* | **0.4101** | **0.4099** | **0.4100** | **0.4099** |
| RandomForest | 0.4067 | 0.4107 | 0.4070 | 0.4083 |
| SVM_RBF | 0.3916 | 0.3940 | 0.3926 | 0.3930 |
| KNN | 0.3782 | 0.3766 | 0.3776 | 0.3742 |
| DecisionTree | 0.3681 | 0.3682 | 0.3691 | 0.3685 |

### Selected Model (`LogisticRegression`) Cross-Subject Confusion Matrix

Rows = True label (`left_tap`, `right_tap`, `rest`), Columns = Predicted label:

| True \ Pred | `left_tap` | `right_tap` | `rest` |
|---|---:|---:|---:|
| **`left_tap`** | 170 | 124 | 113 |
| **`right_tap`** | 133 | 168 | 112 |
| **`rest`** | 111 | 109 | 150 |

## 3. Within-Subject Evaluation (`StratifiedKFold`, 5 folds per subject)

Evaluated independently within each subject and averaged across all 14 subjects:

| Model | Mean Accuracy (± std) | Mean Precision (Macro) | Mean Recall (Macro) | Mean F1 (Macro ± std) |
|---|---:|---:|---:|---:|
| **LogisticRegression** | **0.4316 ± 0.0821** | **0.4329** | **0.4178** | **0.4188 ± 0.0803** |
| RandomForest | 0.4245 ± 0.1009 | 0.3951 | 0.3994 | 0.3910 ± 0.1091 |
| SVM_RBF | 0.4316 ± 0.1066 | 0.3770 | 0.3934 | 0.3731 ± 0.1019 |
| DecisionTree | 0.3955 ± 0.0955 | 0.3818 | 0.3805 | 0.3796 ± 0.0972 |
| KNN | 0.3831 ± 0.0920 | 0.3623 | 0.3576 | 0.3446 ± 0.0968 |

Per-subject `LogisticRegression` within-subject accuracy ranged from `0.2521` (`sub-7`, 119 epochs) to `0.6026` (`sub-6`, 78 epochs).

## 4. Honest Interpretation & Limitations

- Including all 14 subjects (`1,190` clean epochs vs `386` on 5 subjects) improved cross-subject generalization from `0.3964` (`RandomForest` on 5 subjects) to **`0.4101`** (`LogisticRegression` on 14 subjects), with `LogisticRegression` leading both cross-subject (`0.4099` Macro F1) and within-subject (`0.4188` Macro F1) evaluation.
- Overall performance remains modestly above 3-class chance (`33.33%`), which is expected for 19-channel non-invasive EEG motor execution using statistical and Welch band-power features without subject-specific spatial filters (CSP/FBCSP) or deep temporal models.
- Evaluation plots are saved in `bci/reports/model_comparison.png` and `bci/reports/confusion_matrix.png`, and machine-readable metrics in `bci/reports/metrics.json`.
