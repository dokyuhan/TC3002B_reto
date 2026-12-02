"""Logistic regression baseline on flattened Markov CNN tensors for pairwise or AI plagiarism.

Usage (from repository root):
    uv run --group train python -m model_training.baseline --task pairwise_plagiarism
    uv run --group train python -m model_training.baseline --task ai_plagiarism
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from model_training import config
from model_training.config import get_task_profile
from model_training.data.data_loader import exclude_sources, load_split
from model_training.training.metrics import (
    compute_metrics,
    format_per_source,
    format_summary,
    per_source,
    select_threshold,
)
from src.models.registry import TASK_AI_PLAGIARISM, TASK_PAIRWISE_PLAGIARISM


def flat(split: dict) -> np.ndarray:
    """Flatten each `(C, K, K)` tensor sample into a `C * K * K` feature vector."""
    return split["X"].reshape(len(split["y"]), -1)


def main() -> None:
    """Fit logistic regression on train, select threshold on val, and evaluate holdout splits."""
    parser = argparse.ArgumentParser(description="Logistic regression baseline on Markov tensors.")
    parser.add_argument(
        "--task",
        choices=[TASK_PAIRWISE_PLAGIARISM, TASK_AI_PLAGIARISM],
        default=TASK_PAIRWISE_PLAGIARISM,
    )
    args = parser.parse_args()
    profile = get_task_profile(args.task)

    train = exclude_sources(
        load_split(
            profile.train_path,
            expected_channels=profile.in_channels,
            n_matrix_channels=profile.n_matrix_channels,
        ),
        profile.exclude_train_sources,
    )
    val = exclude_sources(
        load_split(
            profile.val_path,
            expected_channels=profile.in_channels,
            n_matrix_channels=profile.n_matrix_channels,
        ),
        profile.exclude_train_sources,
    )
    class_weight = "balanced" if profile.pos_weight == "auto" else None
    model = LogisticRegression(
        max_iter=2000,
        random_state=config.SEED,
        class_weight=class_weight,
    )
    model.fit(flat(train), train["y"])
    threshold = select_threshold(
        val["y"],
        model.predict_proba(flat(val))[:, 1],
        metric=profile.threshold_metric,
    )

    eval_splits: list[tuple[str, str]] = [("val", profile.val_path), ("test", profile.test_path)]
    if profile.ir_plag_path:
        eval_splits.append(("ir_plag", profile.ir_plag_path))

    results = {}
    for name, path in eval_splits:
        d = load_split(
            path,
            expected_channels=profile.in_channels,
            n_matrix_channels=profile.n_matrix_channels,
        )
        probs = model.predict_proba(flat(d))[:, 1]
        metrics = compute_metrics(d["y"], probs, threshold)
        if "source" in d:
            metrics["per_source"] = per_source(d["source"], d["y"], probs, threshold)
            print(format_summary(metrics, f"Logistic baseline ({profile.task}): {name}"))
            print(format_per_source(metrics["per_source"]), "\n")
        else:
            print(format_summary(metrics, f"Logistic baseline ({profile.task}): {name}"), "\n")
        results[name] = metrics

    out_path = Path(profile.baseline_metrics_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
