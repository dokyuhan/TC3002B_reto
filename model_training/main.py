"""CLI entrypoint for building CNN matrices, training, evaluating, and predicting."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from model_training import config
from model_training.config import TaskProfile, get_task_profile
from model_training.data.build_matrices import convert, convert_diagnostic, convert_single_file
from model_training.data.data_loader import get_data_info, load_task_split, make_dataloader
from model_training.data.features import AI_PLAGIARISM_INPUT_SPEC, PAIRWISE_INPUT_SPEC
from model_training.training.metrics import (
    compute_metrics,
    format_per_source,
    format_summary,
    per_level,
    per_source,
    save_metrics,
    select_threshold,
)
from src.models.registry import TASK_AI_PLAGIARISM, TASK_PAIRWISE_PLAGIARISM


def resolve_pos_weight(y: np.ndarray, pos_weight: str | float | None) -> float | None:
    """Resolve positive class weight (`'auto'` balances class counts via `n_neg / n_pos`)."""
    if pos_weight == "auto":
        return float((y == 0).sum() / max((y == 1).sum(), 1))
    return None if pos_weight is None else float(pos_weight)


def build_data(profile: TaskProfile) -> None:
    """Convert AST state sequences under dataset/preprocessed into CNN matrices."""
    converter = convert_single_file if profile.in_channels == 1 else convert
    for name, path in converter(profile.sequences_path, profile.processed_dir).items():
        print(f"{name}: {path}")
    if profile.ir_plag_sequences_path and profile.ir_plag_path:
        print(
            f"ir_plag: {convert_diagnostic(profile.ir_plag_sequences_path, profile.ir_plag_path)}"
        )


def train(profile: TaskProfile) -> None:
    """Train the CNN on train/val, select a validation threshold, and save the best checkpoint."""
    from model_training.network.checkpoints import save_checkpoint
    from model_training.network.cnn_torch import MarkovCNN
    from model_training.training.trainer import TrainConfig, fit, run_inference
    from model_training.utils import get_device, set_seed

    set_seed(config.SEED)
    device = get_device(config.DEVICE)
    train_data = load_task_split(profile, profile.train_path, apply_source_exclusions=True)
    val_data = load_task_split(profile, profile.val_path, apply_source_exclusions=True)
    info = get_data_info(train_data["X"])
    if info != get_data_info(val_data["X"]):
        raise ValueError("train and val splits have mismatched dimensions")

    pos_weight = resolve_pos_weight(train_data["y"], profile.pos_weight)
    print(
        f"Task: {profile.task} | Device: {device} | train={len(train_data['y'])} "
        f"val={len(val_data['y'])} | {info} | pos_weight={pos_weight}"
    )

    model = MarkovCNN(
        **info,
        conv_channels=profile.conv_channels,
        hidden_dim=profile.hidden_dim,
        dropout=profile.dropout,
        pool_size=config.POOL_SIZE,
    )
    cfg = TrainConfig(
        batch_size=profile.batch_size,
        lr=config.LEARNING_RATE,
        epochs=config.EPOCHS,
        patience=profile.patience,
        min_delta=profile.min_delta,
        weight_decay=profile.weight_decay,
        seed=config.SEED,
        pos_weight=pos_weight,
    )
    train_loader = make_dataloader(train_data, cfg.batch_size, shuffle=True, seed=cfg.seed)
    val_loader = make_dataloader(val_data, cfg.batch_size)

    history, best_epoch = fit(model, train_loader, val_loader, cfg, device, profile.checkpoint_path)

    _, val_probs, val_y = run_inference(
        model, val_loader, device, symmetric=profile.symmetric_eval
    )
    threshold = select_threshold(val_y, val_probs, metric=profile.threshold_metric)
    input_spec = AI_PLAGIARISM_INPUT_SPEC if profile.in_channels == 1 else PAIRWISE_INPUT_SPEC
    save_checkpoint(
        profile.checkpoint_path,
        model,
        threshold=threshold,
        extra={
            "task": profile.task,
            "language": profile.language,
            "best_epoch": best_epoch,
            "val_loss": history[best_epoch - 1]["val_loss"],
            "input_spec": input_spec,
            "pos_weight": pos_weight,
            "excluded_sources": list(profile.exclude_train_sources),
        },
    )
    print(
        f"\nBest epoch: {best_epoch} | validation threshold ({profile.threshold_metric}): {threshold:.2f}"
    )
    print(
        format_summary(
            compute_metrics(val_y, val_probs, threshold, class_names=profile.class_names_map),
            "Validation",
        )
    )

    history_path = Path(profile.history_path)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    print(f"\nCheckpoint: {profile.checkpoint_path} | history: {profile.history_path}")


def evaluate(
    profile: TaskProfile,
    data_path: str | None = None,
    out_path: str | None = None,
) -> None:
    """Evaluate the saved checkpoint and write metrics JSON."""
    from model_training.network.predictor import Predictor

    target_data = data_path or profile.test_path
    target_out = out_path or profile.test_metrics_path
    predictor = Predictor(profile.checkpoint_path, config.DEVICE, profile.threshold_override)
    test = load_task_split(profile, target_data)
    probs = predictor.predict_proba(test["X"], symmetric=profile.symmetric_eval)
    metrics = compute_metrics(
        test["y"],
        probs,
        predictor.threshold,
        class_names=profile.class_names_map,
    )
    print(format_summary(metrics, f"Evaluation ({profile.task}): {target_data}"))
    if "source" in test:
        metrics["per_source"] = per_source(
            test["source"],
            test["y"],
            probs,
            predictor.threshold,
            class_names=profile.class_names_map,
        )
        print("\n" + format_per_source(metrics["per_source"]))
    if "levels" in test:
        metrics["per_level"] = per_level(test["levels"], test["y"], probs, predictor.threshold)
        print("\nPer level accuracy:")
        for lv, info in metrics["per_level"].items():
            print(f"  {lv:9s} n={int(info['n']):4d} accuracy={float(info['accuracy']):.3f}")
    save_metrics(target_out, metrics)
    print(f"\nSaved metrics to {target_out}")


def predict(profile: TaskProfile, index: int | None) -> None:
    """Predict probabilities on the test split (all samples or a single index)."""
    from model_training.network.predictor import Predictor

    predictor = Predictor(profile.checkpoint_path, config.DEVICE, profile.threshold_override)
    with np.load(profile.test_path) as f:
        if "X" not in f.files:
            raise KeyError(f"{profile.test_path} must contain key 'X' (found {f.files})")
        X = f["X"][[index]] if index is not None else f["X"]
    probs, labels = predictor.predict(X, symmetric=profile.symmetric_eval)

    print(f"Task: {profile.task} | Threshold: {predictor.threshold:.2f}")
    for i, (pr, lb) in enumerate(zip(probs[: config.PREDICT_MAX_SHOW], labels[: config.PREDICT_MAX_SHOW])):
        idx = index if index is not None else i
        print(f"sample {idx}: P(pos)={pr:.4f} -> label={lb}")


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser for `model_training.main`."""
    parser = argparse.ArgumentParser(description="Train, evaluate, or predict with the Markov CNN.")
    parser.add_argument(
        "--task",
        choices=[TASK_PAIRWISE_PLAGIARISM, TASK_AI_PLAGIARISM],
        default=TASK_PAIRWISE_PLAGIARISM,
        help="Target task profile (default: pairwise_plagiarism).",
    )
    parser.add_argument(
        "-l",
        "--language",
        choices=["java", "python"],
        default="java",
        help="Target language for ai_plagiarism (default: java).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build-data", help="Build transition matrix .npz splits under dataset/processed")
    sub.add_parser("train", help="Train CNN and save best checkpoint")
    ev = sub.add_parser("evaluate", help="Evaluate checkpoint on test or custom --data .npz")
    ev.add_argument("--data", default=None, help="Path to .npz split to evaluate")
    ev.add_argument("--out", default=None, help="Path to output metrics JSON")
    ev.add_argument(
        "--ir-plag",
        action="store_true",
        help="Evaluate IR Plag diagnostic split (pairwise_plagiarism task only)",
    )
    pr = sub.add_parser("predict", help="Run predictions on test split")
    pr.add_argument("--index", type=int, default=None, help="Predict only one sample index")
    return parser


def resolve_evaluate_targets(
    profile: TaskProfile,
    args: argparse.Namespace,
) -> tuple[str | None, str | None]:
    """Resolve `(data_path, out_path)` for `evaluate`, rejecting `--ir-plag` on unsupported tasks."""
    if args.ir_plag:
        if not profile.ir_plag_path or not profile.ir_plag_metrics_path:
            raise ValueError(f"--ir-plag is only supported for {TASK_PAIRWISE_PLAGIARISM}")
        return profile.ir_plag_path, profile.ir_plag_metrics_path
    return args.data, args.out


def main() -> None:
    """CLI entrypoint supporting `build-data`, `train`, `evaluate`, and `predict`."""
    args = build_parser().parse_args()
    profile = get_task_profile(args.task, language=args.language)
    if args.command == "build-data":
        build_data(profile)
    elif args.command == "train":
        train(profile)
    elif args.command == "evaluate":
        data_path, out_path = resolve_evaluate_targets(profile, args)
        evaluate(profile, data_path, out_path)
    else:
        predict(profile, args.index)


if __name__ == "__main__":
    main()
