"""Binary classification metrics, threshold selection, and per source reporting."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

CLASS_NAMES = {0: "clean", 1: "plagiarized"}


def compute_metrics(
    y_true: np.ndarray,
    probs: np.ndarray,
    threshold: float = 0.5,
    class_names: dict[int, str] | None = None,
) -> dict:
    """Compute accuracy, balanced accuracy, precision, recall, F1, FPR, ROC AUC, and PR AUC."""
    y_true = np.asarray(y_true).astype(int)
    probs = np.asarray(probs, dtype=float)
    y_pred = (probs >= threshold).astype(int)
    names = CLASS_NAMES if class_names is None else class_names

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    has_both = y_true.min() != y_true.max()
    return {
        "threshold": float(threshold),
        "n_samples": len(y_true),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": (
            float(balanced_accuracy_score(y_true, y_pred))
            if has_both
            else float(accuracy_score(y_true, y_pred))
        ),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "false_positive_rate": float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0,
        "roc_auc": float(roc_auc_score(y_true, probs)) if has_both else None,
        "pr_auc": float(average_precision_score(y_true, probs)) if has_both else None,
        "class_names": {str(k): v for k, v in names.items()},
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def select_threshold(
    y_true: np.ndarray,
    probs: np.ndarray,
    grid: np.ndarray | None = None,
    metric: str = "f1",
) -> float:
    """Return the threshold maximizing `f1` or `balanced_accuracy` (ties broken toward 0.5)."""
    grid = np.round(np.linspace(0.05, 0.95, 91), 4) if grid is None else np.asarray(grid)
    y_true = np.asarray(y_true).astype(int)
    probs = np.asarray(probs, dtype=float)
    if metric == "balanced_accuracy":
        scores = np.array(
            [balanced_accuracy_score(y_true, (probs >= t).astype(int)) for t in grid]
        )
    elif metric == "f1":
        scores = np.array(
            [f1_score(y_true, (probs >= t).astype(int), zero_division=0) for t in grid]
        )
    else:
        raise ValueError(
            f"Unsupported threshold metric '{metric}'. Expected 'f1' or 'balanced_accuracy'."
        )
    best = np.flatnonzero(scores >= scores.max() - 1e-12)
    return float(grid[best[np.argmin(np.abs(grid[best] - 0.5))]])


def threshold_for_fpr(
    y_true: np.ndarray,
    probs: np.ndarray,
    target_fpr: float = 0.05,
    min_threshold: float = 0.01,
) -> float:
    """Return the lowest threshold >= `min_threshold` achieving `false_positive_rate <= target_fpr`."""
    y_arr = np.asarray(y_true).astype(int)
    neg_probs = np.asarray(probs, dtype=float)[y_arr == 0]
    if neg_probs.size == 0:
        return float(round(min_threshold, 2))
    for t in np.arange(min_threshold, 1.0, 0.01):
        threshold = float(round(t, 2))
        if float((neg_probs >= threshold).mean()) <= target_fpr:
            return threshold
    return 0.99


def per_source(
    sources: np.ndarray,
    y_true: np.ndarray,
    probs: np.ndarray,
    threshold: float = 0.5,
    class_names: dict[int, str] | None = None,
) -> dict[str, dict[str, object]]:
    """Compute per generator / author accuracy breakdown."""
    sources_arr = np.asarray(sources)
    y_arr = np.asarray(y_true).astype(int)
    y_pred = (np.asarray(probs, dtype=float) >= threshold).astype(int)
    names = {0: "human", 1: "ai"} if class_names is None else class_names
    out: dict[str, dict[str, object]] = {}
    for src in sorted({str(s) for s in sources_arr.tolist()}):
        mask = sources_arr == src
        unique_labels = set(y_arr[mask].tolist())
        if len(unique_labels) == 1:
            label = names[next(iter(unique_labels))]
        else:
            label = "mixed"
        out[src] = {
            "n": int(mask.sum()),
            "label": label,
            "correct": float((y_pred[mask] == y_arr[mask]).mean()),
        }
    return out


def per_level(
    levels: np.ndarray,
    y_true: np.ndarray,
    probs: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, dict[str, object]]:
    """Compute per obfuscation level (`L1`..`L6` / `NON_PLAG`) accuracy breakdown."""
    levels_arr = np.asarray(levels)
    y_arr = np.asarray(y_true).astype(int)
    pred = np.asarray(probs, dtype=float) >= threshold
    out: dict[str, dict[str, object]] = {}
    for lv in sorted({str(val) for val in levels_arr.tolist()}):
        mask = levels_arr == lv
        out[lv] = {
            "n": int(mask.sum()),
            "accuracy": float((pred[mask] == (y_arr[mask] == 1)).mean()),
        }
    return out


def format_per_source(breakdown: dict[str, dict[str, object]]) -> str:
    """Format per source accuracy breakdown as a readable table."""
    lines = ["Per source accuracy:"]
    for src, info in breakdown.items():
        lines.append(f"  {src:10s} ({info['label']:5s}, n={info['n']:4d}): {float(info['correct']):.4f}")
    return "\n".join(lines)


def format_summary(m: dict, title: str = "Results") -> str:
    """Format a metrics dictionary into a readable terminal summary."""
    (tn, fp), (fn, tp) = m["confusion_matrix"]
    pr_auc = "n/a" if m["pr_auc"] is None else f"{m['pr_auc']:.4f}"
    roc_auc = "n/a" if m.get("roc_auc") is None else f"{m['roc_auc']:.4f}"
    return "\n".join(
        [
            f"=== {title} (n={m['n_samples']}, threshold={m['threshold']:.2f}) ===",
            f"Accuracy : {m['accuracy']:.4f} (balanced: {m['balanced_accuracy']:.4f})",
            f"Precision: {m['precision']:.4f}",
            f"Recall   : {m['recall']:.4f}",
            f"F1 score : {m['f1']:.4f}",
            f"FPR      : {m['false_positive_rate']:.4f}",
            f"ROC AUC  : {roc_auc}",
            f"PR AUC   : {pr_auc}",
            "Confusion matrix (rows = true, cols = predicted):",
            f"  true 0: {tn:9d}  {fp:9d}",
            f"  true 1: {fn:9d}  {tp:9d}",
        ]
    )


def save_metrics(path: str | Path, metrics: dict) -> None:
    """Write metrics JSON to disk, creating parent directories if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
