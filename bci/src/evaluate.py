"""Generate evaluation plots (model comparison and confusion matrices) from real metrics.json."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bci.src.preprocess import load_bci_config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bci.evaluate")


def generate_evaluation_plots(metrics_path: str | Path, reports_dir: str | Path) -> list[Path]:
    m_path = Path(metrics_path)
    if not m_path.exists():
        raise FileNotFoundError(f"Metrics file not found: {m_path}. Run training first.")

    metrics: dict[str, Any] = json.loads(m_path.read_text(encoding="utf-8"))
    out_dir = Path(reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    cross_models = metrics.get("cross_subject_group_kfold", {}).get("models", {})
    within_models = metrics.get("within_subject_stratified_kfold", {}).get("models", {})
    model_names = list(within_models.keys() or cross_models.keys())
    class_names = metrics.get("classes", [])
    selected_model = metrics.get("selected_model", model_names[0] if model_names else "")
    chance = float(metrics.get("chance_accuracy", 0.3333))

    # 1. Model Comparison Bar Plot
    if model_names:
        fig, ax = plt.subplots(figsize=(10, 5.2))
        x = np.arange(len(model_names))
        width = 0.22

        cross_acc = [cross_models.get(m, {}).get("accuracy", 0.0) for m in model_names]
        cross_f1 = [cross_models.get(m, {}).get("f1_macro", 0.0) for m in model_names]
        within_acc = [within_models.get(m, {}).get("mean_accuracy", 0.0) for m in model_names]
        within_f1 = [within_models.get(m, {}).get("mean_f1_macro", 0.0) for m in model_names]

        ax.bar(x - 1.5 * width, cross_acc, width, label="Cross-Subject Acc (GroupKFold)", color="#2563eb")
        ax.bar(x - 0.5 * width, cross_f1, width, label="Cross-Subject Macro F1", color="#60a5fa")
        ax.bar(x + 0.5 * width, within_acc, width, label="Within-Subject Acc (5-Fold)", color="#059669")
        ax.bar(x + 1.5 * width, within_f1, width, label="Within-Subject Macro F1", color="#34d399")
        ax.axhline(chance, color="#dc2626", linestyle="--", linewidth=1.2, label=f"Chance ({chance:.2%})")

        ax.set_ylabel("Score")
        ax.set_title(f"NeuroCare-BCI Classifier Comparison ({metrics.get('task_mode', '3class')})")
        ax.set_xticks(x)
        ax.set_xticklabels(model_names, rotation=15, ha="right")
        ax.set_ylim(0.0, 1.05)
        ax.legend(loc="upper right", fontsize=8)
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        plt.tight_layout()

        comp_path = out_dir / "model_comparison.png"
        fig.savefig(comp_path, dpi=150)
        plt.close(fig)
        generated.append(comp_path)
        logger.info("Saved model comparison plot: %s", comp_path)

    # 2. Confusion Matrices (Cross-Subject & Within-Subject) for Selected Best Model
    if selected_model and class_names:
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
        panels = [
            ("Cross-Subject (GroupKFold)", cross_models.get(selected_model, {}).get("confusion_matrix")),
            ("Within-Subject (Pooled 5-Fold)", within_models.get(selected_model, {}).get("pooled_confusion_matrix")),
        ]
        for ax, (title, cm_data) in zip(axes, panels):
            if cm_data is None:
                ax.set_visible(False)
                continue
            cm = np.asarray(cm_data)
            im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
            ax.set_title(f"{selected_model}\n{title}", fontsize=10)
            ax.set_xticks(np.arange(len(class_names)))
            ax.set_yticks(np.arange(len(class_names)))
            ax.set_xticklabels(class_names, rotation=20, ha="right")
            ax.set_yticklabels(class_names)
            ax.set_xlabel("Predicted Label")
            ax.set_ylabel("True Label")

            thresh = cm.max() / 2.0 if cm.size else 0.0
            for i in range(cm.shape[0]):
                for j in range(cm.shape[1]):
                    ax.text(
                        j,
                        i,
                        str(cm[i, j]),
                        ha="center",
                        va="center",
                        color="white" if cm[i, j] > thresh else "black",
                        fontsize=10,
                    )
            fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

        plt.tight_layout()
        cm_path = out_dir / "confusion_matrix.png"
        fig.savefig(cm_path, dpi=150)
        plt.close(fig)
        generated.append(cm_path)
        logger.info("Saved confusion matrix plot: %s", cm_path)

    return generated


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate evaluation plots from BCI metrics.")
    parser.add_argument("--config", type=Path, default=Path("bci/configs/default.yaml"))
    args = parser.parse_args()
    cfg = load_bci_config(args.config)
    reports_dir = Path(cfg.get("training", {}).get("reports_dir", "bci/reports"))
    generate_evaluation_plots(reports_dir / "metrics.json", reports_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
