"""Unit tests for dual task model_training config, features, matrices, CLI, and metrics."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from model_training.config import get_task_profile
from model_training.data.build_matrices import convert_single_file
from model_training.data.data_loader import load_task_split
from model_training.data.features import validate_features
from model_training.main import build_parser, resolve_evaluate_targets
from model_training.training.metrics import (
    compute_metrics,
    per_level,
    per_source,
    select_threshold,
    threshold_for_fpr,
)


def test_task_profiles_cover_pairwise_and_ai_plagiarism() -> None:
    """TaskProfile registry exposes distinct channel, metric, and manifest rules per task."""
    pair = get_task_profile("pairwise_plagiarism")
    ai = get_task_profile("ai_plagiarism")

    assert pair.in_channels == 3
    assert pair.n_matrix_channels == 2
    assert pair.symmetric_eval is True
    assert pair.ir_plag_metrics_path is not None
    assert ai.in_channels == 1
    assert ai.n_matrix_channels == 1
    assert ai.symmetric_eval is False
    assert ai.pos_weight == "auto"
    assert ai.class_names == ("human", "ai")
    assert ai.conv_channels == (32, 64)
    assert ai.hidden_dim == 128
    assert ai.dropout == pytest.approx(0.1)
    assert ai.weight_decay == pytest.approx(0.0)
    assert ai.weights_name == "cnn_java_weights.npz"

    ai_py = get_task_profile("ai_plagiarism", language="python")
    assert ai_py.language == "python"
    assert ai_py.weights_name == "cnn_python_weights.npz"
    assert ai_py.metadata_name == "cnn_python_metadata.json"
    assert ai_py.sequences_path.endswith("human_vs_ai_python_sequences.npz")

    with pytest.raises(ValueError, match="Unsupported task"):
        get_task_profile("unknown_task")


def test_validate_features_supports_single_and_pairwise_channels() -> None:
    """Feature validation enforces row stochastic matrix channels and derived channel bounds."""
    p_a = np.eye(12, dtype=np.float32)[None, :, :]
    p_b = np.roll(np.eye(12, dtype=np.float32), 1, axis=1)[None, :, :]

    single_x = p_a[:, None, :, :]
    validate_features(single_x, expected_channels=1, n_matrix_channels=1)

    pair_x = np.stack([p_a, p_b, p_a - p_b], axis=1)
    validate_features(pair_x, expected_channels=3, n_matrix_channels=2)

    with pytest.raises(ValueError, match="Expected 1"):
        validate_features(pair_x, expected_channels=1, n_matrix_channels=1)


def test_convert_single_file_and_load_task_split_preserve_sources(tmp_path: Path) -> None:
    """convert_single_file produces 1 channel splits readable via load_task_split."""
    seq_path = tmp_path / "human_vs_ai_sequences.npz"
    payload: dict[str, np.ndarray] = {"num_states": np.asarray(12, dtype=np.int32)}
    for split in ("train", "val", "test"):
        payload[f"{split}_tokens"] = np.array([0, 1, 2, 3, 4, 5, 6, 7], dtype=np.int8)
        payload[f"{split}_offsets"] = np.array([0, 4, 8], dtype=np.int64)
        payload[f"{split}_y"] = np.array([0, 1], dtype=np.int64)
        payload[f"{split}_group_ids"] = np.array(["block0", "block0"])
        payload[f"{split}_sources"] = np.array(["human", "chatgpt"])
    np.savez(seq_path, **payload)

    out_dir = tmp_path / "processed"
    paths = convert_single_file(seq_path, out_dir)
    assert set(paths.keys()) == {"train", "val", "test"}

    ai_profile = get_task_profile("ai_plagiarism")
    split_data = load_task_split(ai_profile, paths["test"])
    assert split_data["X"].shape == (2, 1, 12, 12)
    assert list(split_data["y"]) == [0, 1]
    assert list(split_data["source"]) == ["human", "chatgpt"]


def test_metrics_compute_roc_auc_balanced_accuracy_per_source_and_low_fpr() -> None:
    """Shared training metrics compute exact rounded thresholds, fast FPR cap, and per source."""
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    probs = np.array([0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9])
    sources = np.array(["human", "human", "human", "human", "chatgpt", "chatgpt", "qwen", "qwen"])

    m = compute_metrics(y, probs, threshold=0.5, class_names={0: "human", 1: "ai"})
    assert m["roc_auc"] == pytest.approx(1.0)
    assert m["balanced_accuracy"] == pytest.approx(1.0)
    assert m["class_names"] == {"0": "human", "1": "ai"}

    thr_bal = select_threshold(y, probs, metric="balanced_accuracy")
    assert thr_bal == 0.5

    thr_low = threshold_for_fpr(y, probs, target_fpr=0.05)
    assert thr_low == 0.41

    breakdown = per_source(sources, y, probs, threshold=0.5, class_names={0: "human", 1: "ai"})
    assert breakdown["human"]["correct"] == pytest.approx(1.0)
    assert breakdown["chatgpt"]["correct"] == pytest.approx(1.0)
    assert breakdown["qwen"]["correct"] == pytest.approx(1.0)


def test_model_training_cli_accepts_ir_plag_and_computes_per_level() -> None:
    """CLI parser handles --ir-plag on pairwise_plagiarism, rejects it on ai_plagiarism, and computes per_level."""
    parser = build_parser()
    pair_args = parser.parse_args(["--task", "pairwise_plagiarism", "evaluate", "--ir-plag"])
    pair_profile = get_task_profile(pair_args.task)
    data_path, out_path = resolve_evaluate_targets(pair_profile, pair_args)
    assert data_path == pair_profile.ir_plag_path
    assert out_path == pair_profile.ir_plag_metrics_path

    ai_args = parser.parse_args(["--task", "ai_plagiarism", "evaluate", "--ir-plag"])
    ai_profile = get_task_profile(ai_args.task)
    with pytest.raises(ValueError, match="--ir-plag"):
        resolve_evaluate_targets(ai_profile, ai_args)

    levels = np.array(["L1", "L1", "L2", "NON_PLAG"])
    y = np.array([1, 1, 1, 0])
    probs = np.array([0.9, 0.2, 0.8, 0.1])
    lvl = per_level(levels, y, probs, threshold=0.5)
    assert lvl["L1"] == {"n": 2, "accuracy": pytest.approx(0.5)}
    assert lvl["L2"] == {"n": 1, "accuracy": pytest.approx(1.0)}
    assert lvl["NON_PLAG"] == {"n": 1, "accuracy": pytest.approx(1.0)}


def test_low_fpr_threshold_does_not_force_0_5_floor() -> None:
    from model_training.export_numpy import low_fpr_threshold

    y = np.array([0, 0, 0, 0, 1, 1])
    probs = np.array([0.1, 0.2, 0.3, 0.35, 0.4, 0.45])
    thr = low_fpr_threshold(y, probs, target_fpr=0.05)
    assert thr < 0.5
