"""Train and compare scikit-learn classifiers for motor-execution EEG classification."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupKFold, StratifiedKFold, cross_val_predict
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from bci.src.features import extract_features
from bci.src.loader import (
    LABEL_TO_ID_2CLASS,
    LABEL_TO_ID_3CLASS,
    discover_bids_recordings,
    load_bids_recording,
)
from bci.src.preprocess import load_bci_config, preprocess_recording

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bci.train")


def build_candidate_pipelines(random_state: int = 42) -> dict[str, Pipeline]:
    """Create the five candidate classifiers specified in the Stage-I Report inside sklearn Pipelines."""
    return {
        "LogisticRegression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=2000, random_state=random_state)),
            ]
        ),
        "SVM_RBF": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", SVC(kernel="rbf", C=1.0, probability=True, random_state=random_state)),
            ]
        ),
        "RandomForest": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", RandomForestClassifier(n_estimators=200, random_state=random_state)),
            ]
        ),
        "DecisionTree": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", DecisionTreeClassifier(max_depth=10, random_state=random_state)),
            ]
        ),
        "KNN": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", KNeighborsClassifier(n_neighbors=7)),
            ]
        ),
    }


def _compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_ids: list[int],
    class_names: list[str],
) -> dict[str, Any]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=class_ids).tolist(),
        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=class_ids,
            target_names=class_names,
            output_dict=True,
            zero_division=0,
        ),
    }


def load_dataset_features(config: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str], dict[str, int]]:
    """Load, preprocess (with cache), and extract features across all available subjects."""
    ds_cfg = config.get("dataset", {})
    feat_cfg = config.get("features", {})
    raw_dir = Path(ds_cfg.get("raw_dir", "bci/data/raw"))
    cache_dir = Path(ds_cfg.get("cache_dir", "bci/data/cache"))
    task_mode = ds_cfg.get("task_mode", "3class")

    bids_paths = discover_bids_recordings(raw_dir)
    if not bids_paths:
        raise RuntimeError(f"No BIDS EEG files found in {raw_dir}. Place NEMAR nm000141 files in {raw_dir} first.")

    X_list: list[np.ndarray] = []
    y_list: list[np.ndarray] = []
    groups_list: list[np.ndarray] = []
    feature_names: list[str] = []

    for bp in bids_paths:
        rec = load_bids_recording(bp, task_mode=task_mode)
        prep = preprocess_recording(rec, config=config, cache_dir=cache_dir, use_cache=True)
        X_feat, names = extract_features(
            prep.X_bp,
            prep.X_broad,
            sfreq=prep.sfreq,
            ch_names=prep.ch_names,
            feature_cfg=feat_cfg,
        )
        feature_names = names
        X_list.append(X_feat)
        y_list.append(prep.y)
        groups_list.append(np.array([prep.subject] * len(prep.y)))
        logger.info(
            "Loaded %s: %d epochs (%d dropped), %d features",
            prep.dataset_id,
            len(prep.y),
            prep.n_dropped_epochs,
            X_feat.shape[1],
        )

    X_all = np.vstack(X_list)
    y_all = np.concatenate(y_list)
    groups_all = np.concatenate(groups_list)
    label_to_id = LABEL_TO_ID_3CLASS if task_mode == "3class" else LABEL_TO_ID_2CLASS
    return X_all, y_all, groups_all, feature_names, label_to_id


def train_and_evaluate(config_path: str | Path = "bci/configs/default.yaml") -> dict[str, Any]:
    """Run both Cross-Subject (GroupKFold) and Within-Subject (StratifiedKFold) evaluation, then save best model."""
    config = load_bci_config(config_path)
    ds_cfg = config.get("dataset", {})
    train_cfg = config.get("training", {})

    task_mode = ds_cfg.get("task_mode", "3class")
    random_state = int(train_cfg.get("random_state", 42))
    models_dir = Path(train_cfg.get("models_dir", "bci/models"))
    reports_dir = Path(train_cfg.get("reports_dir", "bci/reports"))
    models_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    X, y, groups, feature_names, label_to_id = load_dataset_features(config)
    id_to_label = {v: k for k, v in label_to_id.items()}
    class_ids = sorted(id_to_label.keys())
    class_names = [id_to_label[cid] for cid in class_ids]
    unique_subjects = sorted(set(groups.tolist()))

    candidates = build_candidate_pipelines(random_state=random_state)

    # 1. Cross-subject GroupKFold
    n_splits_group = min(int(train_cfg.get("n_splits_group", 5)), len(unique_subjects))
    cross_subject_results: dict[str, Any] = {}
    if n_splits_group >= 2:
        gkf = GroupKFold(n_splits=n_splits_group)
        for name, pipe in candidates.items():
            y_pred = cross_val_predict(pipe, X, y, cv=gkf, groups=groups)
            cross_subject_results[name] = _compute_metrics(y, y_pred, class_ids, class_names)
            logger.info(
                "[Cross-Subject GroupKFold] %-18s Acc=%.4f F1_macro=%.4f",
                name,
                cross_subject_results[name]["accuracy"],
                cross_subject_results[name]["f1_macro"],
            )
    else:
        logger.warning("Fewer than 2 subjects available; skipping GroupKFold cross-subject evaluation.")

    # 2. Within-subject StratifiedKFold (evaluated per subject and averaged)
    n_splits_within = int(train_cfg.get("n_splits_within", 5))
    within_subject_results: dict[str, Any] = {}
    for name, pipe in candidates.items():
        subj_accs: list[float] = []
        subj_f1s: list[float] = []
        subj_precs: list[float] = []
        subj_recs: list[float] = []
        all_y_true: list[np.ndarray] = []
        all_y_pred: list[np.ndarray] = []
        per_subject: dict[str, Any] = {}

        for subj in unique_subjects:
            mask = groups == subj
            X_s, y_s = X[mask], y[mask]
            min_class_count = min(int(np.sum(y_s == c)) for c in np.unique(y_s))
            k = min(n_splits_within, min_class_count)
            if k < 2:
                continue
            skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=random_state)
            y_pred_s = cross_val_predict(pipe, X_s, y_s, cv=skf)
            m_s = _compute_metrics(y_s, y_pred_s, class_ids, class_names)
            per_subject[subj] = {
                "n_epochs": int(len(y_s)),
                "accuracy": m_s["accuracy"],
                "f1_macro": m_s["f1_macro"],
            }
            subj_accs.append(m_s["accuracy"])
            subj_f1s.append(m_s["f1_macro"])
            subj_precs.append(m_s["precision_macro"])
            subj_recs.append(m_s["recall_macro"])
            all_y_true.append(y_s)
            all_y_pred.append(y_pred_s)

        pooled = _compute_metrics(
            np.concatenate(all_y_true),
            np.concatenate(all_y_pred),
            class_ids,
            class_names,
        )
        within_subject_results[name] = {
            "mean_accuracy": round(float(np.mean(subj_accs)), 4),
            "std_accuracy": round(float(np.std(subj_accs)), 4),
            "mean_precision_macro": round(float(np.mean(subj_precs)), 4),
            "mean_recall_macro": round(float(np.mean(subj_recs)), 4),
            "mean_f1_macro": round(float(np.mean(subj_f1s)), 4),
            "std_f1_macro": round(float(np.std(subj_f1s)), 4),
            "pooled_confusion_matrix": pooled["confusion_matrix"],
            "per_subject": per_subject,
        }
        logger.info(
            "[Within-Subject %d-Fold]  %-18s Acc=%.4f (+/-%.4f) F1_macro=%.4f (+/-%.4f)",
            n_splits_within,
            name,
            within_subject_results[name]["mean_accuracy"],
            within_subject_results[name]["std_accuracy"],
            within_subject_results[name]["mean_f1_macro"],
            within_subject_results[name]["std_f1_macro"],
        )

    # Select best model from real evaluation results using accuracy, precision, recall, and F1-score
    selection_scores: dict[str, float] = {}
    if cross_subject_results:
        for m, vals in cross_subject_results.items():
            selection_scores[m] = round(
                (vals["accuracy"] + vals["precision_macro"] + vals["recall_macro"] + vals["f1_macro"]) / 4.0,
                4,
            )
        best_model_name = max(
            cross_subject_results.keys(),
            key=lambda m: (
                selection_scores[m],
                cross_subject_results[m]["f1_macro"],
                cross_subject_results[m]["accuracy"],
            ),
        )
    else:
        for m, vals in within_subject_results.items():
            selection_scores[m] = round(
                (
                    vals["mean_accuracy"]
                    + vals["mean_precision_macro"]
                    + vals["mean_recall_macro"]
                    + vals["mean_f1_macro"]
                )
                / 4.0,
                4,
            )
        best_model_name = max(
            within_subject_results.keys(),
            key=lambda m: (
                selection_scores[m],
                within_subject_results[m]["mean_f1_macro"],
                within_subject_results[m]["mean_accuracy"],
            ),
        )

    logger.info("Selected best model: %s (composite score=%.4f)", best_model_name, selection_scores[best_model_name])

    best_pipeline = candidates[best_model_name]
    best_pipeline.fit(X, y)

    artifact = {
        "pipeline": best_pipeline,
        "model_name": best_model_name,
        "task_mode": task_mode,
        "class_names": class_names,
        "label_to_id": label_to_id,
        "id_to_label": id_to_label,
        "feature_names": feature_names,
        "n_training_epochs": int(len(y)),
        "subjects_used": unique_subjects,
        "config": config,
    }
    model_path = models_dir / "best_model.joblib"
    joblib.dump(artifact, model_path, compress=3)
    logger.info("Saved trained model artifact to %s", model_path)

    metrics_payload = {
        "dataset": ds_cfg.get("name", "nemar-nm000141"),
        "dataset_version": ds_cfg.get("version", "v1.0.2"),
        "task_mode": task_mode,
        "classes": class_names,
        "chance_accuracy": round(1.0 / len(class_names), 4),
        "subjects_used": unique_subjects,
        "n_total_epochs": int(len(y)),
        "n_features": len(feature_names),
        "selected_model": best_model_name,
        "selection_criterion": "mean(accuracy, precision_macro, recall_macro, f1_macro)",
        "selection_scores": selection_scores,
        "cross_subject_group_kfold": {
            "n_splits": n_splits_group,
            "models": cross_subject_results,
        },
        "within_subject_stratified_kfold": {
            "n_splits": n_splits_within,
            "models": within_subject_results,
        },
    }
    metrics_path = reports_dir / "metrics.json"
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    logger.info("Saved evaluation metrics to %s", metrics_path)
    return metrics_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Train BCI EEG classifiers and record metrics.")
    parser.add_argument("--config", type=Path, default=Path("bci/configs/default.yaml"))
    args = parser.parse_args()
    train_and_evaluate(args.config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
