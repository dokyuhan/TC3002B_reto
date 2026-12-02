"""Export trained PyTorch CNN weights to NumPy `.npz` format and evaluate parity.

Usage (from repository root):
    uv run --group train python -m model_training.export_numpy --task pairwise_plagiarism
    uv run --group train python -m model_training.export_numpy --task ai_plagiarism
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from model_training.config import LOW_FPR_TARGET, get_task_profile
from model_training.data.data_loader import load_task_split
from model_training.training.metrics import compute_metrics, per_source, threshold_for_fpr
from src.models.cnn_numpy import NumpyCnnClassifier
from src.models.registry import (
    TASK_AI_PLAGIARISM,
    TASK_PAIRWISE_PLAGIARISM,
    ensure_manifest_entry,
    write_model_metadata,
)

MAX_BUNDLE_BYTES = 1_048_576  # 1 MB per model artifact set


def export_weights(state: dict, model_config: dict, path: Path) -> None:
    """Export named `MarkovCNN` weights to a NumPy `.npz` archive."""
    from model_training.network.checkpoints import normalize_state_dict

    normalized = normalize_state_dict(state)

    def _arr(key: str) -> np.ndarray:
        return normalized[key].detach().cpu().numpy().astype(np.float32)

    np.savez(
        path,
        conv1_w=_arr("conv1.weight"),
        conv1_b=_arr("conv1.bias"),
        conv2_w=_arr("conv2.weight"),
        conv2_b=_arr("conv2.bias"),
        fc1_w=_arr("fc1.weight"),
        fc1_b=_arr("fc1.bias"),
        fc2_w=_arr("fc2.weight"),
        fc2_b=_arr("fc2.bias"),
        n_states=np.int64(model_config["n_states"]),
        pool_size=np.int64(model_config["pool_size"]),
    )


def low_fpr_threshold(
    y: np.ndarray,
    probs: np.ndarray,
    target_fpr: float = LOW_FPR_TARGET,
    min_threshold: float = 0.01,
) -> float:
    """Return the smallest threshold >= `min_threshold` with validation FPR <= `target_fpr`."""
    return threshold_for_fpr(y, probs, target_fpr=target_fpr, min_threshold=min_threshold)


def _score_split(clf: NumpyCnnClassifier, x: np.ndarray, symmetric: bool) -> np.ndarray:
    if symmetric:
        return clf.predict_pairs(x[:, 0], x[:, 1])
    return clf.predict_matrices(x[:, 0])


def main() -> None:
    """Export weights, verify PyTorch vs NumPy parity, compute metrics, and register metadata."""
    import torch
    from model_training.network.checkpoints import load_checkpoint

    parser = argparse.ArgumentParser(description="Export trained Markov CNN to NumPy runtime format.")
    parser.add_argument(
        "--task",
        choices=[TASK_PAIRWISE_PLAGIARISM, TASK_AI_PLAGIARISM],
        default=TASK_PAIRWISE_PLAGIARISM,
    )
    parser.add_argument("-l", "--language", choices=["java", "python"], default="java")
    args = parser.parse_args()
    profile = get_task_profile(args.task, language=args.language)

    model, ckpt = load_checkpoint(profile.checkpoint_path)
    profile.models_dir.mkdir(parents=True, exist_ok=True)
    weights_path = profile.models_dir / profile.weights_name
    export_weights(ckpt["state_dict"], ckpt["model_config"], weights_path)
    clf = NumpyCnnClassifier.load(weights_path, expected_in_channels=profile.in_channels)

    splits = {
        "val": load_task_split(profile, profile.val_path),
        "test": load_task_split(profile, profile.test_path),
    }
    if profile.ir_plag_path:
        splits["ir_plag"] = load_task_split(profile, profile.ir_plag_path)

    X = splits["test"]["X"]
    with torch.no_grad():
        torch_logits = model(torch.from_numpy(X)).numpy()
    diff = float(np.abs(torch_logits - clf.predict_logits(X)).max())
    print(f"Max torch vs numpy logit diff (test): {diff:.2e}")
    assert diff < 1e-4, "NumPy and PyTorch forward passes diverged"

    probs = {k: _score_split(clf, d["X"], profile.symmetric_eval) for k, d in splits.items()}
    thr_balanced = float(
        profile.threshold_override if profile.threshold_override is not None else ckpt["threshold"]
    )
    thr_low = threshold_for_fpr(
        splits["val"]["y"],
        probs["val"],
        target_fpr=profile.low_fpr_target,
        min_threshold=profile.min_low_fpr_threshold,
    )

    print(
        f"Thresholds ({profile.task}): balanced={thr_balanced:.2f} | "
        f"low_fpr={thr_low:.2f} (val FPR <= {profile.low_fpr_target:.0%})"
    )

    metric_keys = (
        "threshold",
        "n_samples",
        "accuracy",
        "balanced_accuracy",
        "precision",
        "recall",
        "f1",
        "false_positive_rate",
        "roc_auc",
        "pr_auc",
    )
    metrics_block: dict[str, object] = {}
    for mode, thr in (("balanced", thr_balanced), ("low_fpr", thr_low)):
        for name, split_data in splits.items():
            m = compute_metrics(
                split_data["y"],
                probs[name],
                thr,
                class_names=profile.class_names_map,
            )
            metrics_block[f"{mode}_{name}"] = {k: m[k] for k in metric_keys}
            print(
                f"  {mode:8s} {name:8s} acc={m['accuracy']:.3f} bal_acc={m['balanced_accuracy']:.3f} "
                f"recall={m['recall']:.3f} FPR={m['false_positive_rate']:.3f} "
                f"F1={m['f1']:.3f} PR_AUC={m['pr_auc']:.3f}"
            )
            if name == "test" and "source" in split_data:
                metrics_block[f"{mode}_test_per_source"] = per_source(
                    split_data["source"],
                    split_data["y"],
                    probs[name],
                    thr,
                    class_names=profile.class_names_map,
                )

    meta_path = profile.models_dir / profile.metadata_name
    n_states = int(ckpt["model_config"]["n_states"])
    extra = ckpt.get("extra", {})
    meta: dict[str, object] = {
        "task": profile.task,
        "kind": "cnn",
        "display_name": profile.display_name,
        "artifact": weights_path.name,
        "model_version": profile.model_version,
        "threshold": thr_balanced,
        "threshold_low_fpr": thr_low,
        "smoothing_alpha": 0.0,
        "num_states": n_states,
        "strip_boilerplate": profile.strip_boilerplate,
        "supported_languages": list(profile.supported_languages),
        "input_channels": profile.in_channels,
        "dataset": profile.dataset_name,
    }
    if profile.unit:
        meta["unit"] = profile.unit
    with np.load(profile.train_path, allow_pickle=False) as train_npz:
        if "state_names" in train_npz.files:
            meta["state_names"] = [str(n) for n in train_npz["state_names"]]
    if profile.include_training_metadata:
        meta["training"] = {
            "best_epoch": extra.get("best_epoch"),
            "pos_weight": extra.get("pos_weight"),
            "excluded_sources": extra.get("excluded_sources", []),
        }
    meta[profile.metadata_metrics_key] = metrics_block

    write_model_metadata(meta_path, meta)
    manifest_metadata_name = (
        "cnn_metadata.json" if profile.task == TASK_AI_PLAGIARISM else profile.metadata_name
    )
    ensure_manifest_entry(
        profile.models_dir,
        model_id="cnn",
        metadata_filename=manifest_metadata_name,
        task=profile.task,
        num_states=n_states,
        default_model=profile.default_model,
        tfidf_artifact=profile.tfidf_artifact,
    )
    total_bytes = weights_path.stat().st_size + meta_path.stat().st_size
    if total_bytes >= MAX_BUNDLE_BYTES:
        raise RuntimeError(
            f"Serialized CNN artifact set exceeds 1 MB limit: {total_bytes} bytes"
        )
    print(f"\nSaved: {weights_path} and {meta_path}")


if __name__ == "__main__":
    main()
