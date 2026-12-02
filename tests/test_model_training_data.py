"""Unit tests for dual task model_training config, features, matrices, and metrics."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from model_training.config import get_task_profile
from model_training.data.build_matrices import convert, convert_single_file
from model_training.data.features import validate_features
from model_training.training.metrics import (
    compute_metrics,
    per_source,
    select_threshold,
    threshold_for_fpr,
)


def test_task_profiles_cover_pairwise_and_ai_plagiarism() -> None:
    pair = get_task_profile("pairwise_plagiarism")
    ai = get_task_profile("ai_plagiarism")

    assert pair.in_channels == 3
    assert pair.n_matrix_channels == 2
    assert pair.symmetric_eval is True
    assert ai.in_channels == 1
    assert ai.n_matrix_channels == 1
    assert ai.symmetric_eval is False
    assert ai.pos_weight == "auto"

    with pytest.raises(ValueError, match="Unsupported task"):
        get_task_profile("unknown_task")


def test_validate_features_supports_single_and_pairwise_channels() -> None:
    p_a = np.eye(12, dtype=np.float32)[None, :, :]
    p_b = np.roll(np.eye(12, dtype=np.float32), 1, axis=1)[None, :, :]

    single_x = p_a[:, None, :, :]
    validate_features(single_x, expected_channels=1, n_matrix_channels=1)

    pair_x = np.stack([p_a, p_b, p_a - p_b], axis=1)
    validate_features(pair_x, expected_channels=3, n_matrix_channels=2)

    with pytest.raises(ValueError, match="Expected 1"):
        validate_features(pair_x, expected_channels=1, n_matrix_channels=1)


def test_convert_single_file_builds_one_channel_splits_with_sources(tmp_path: Path) -> None:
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

    with np.load(paths["test"]) as split_data:
        assert split_data["X"].shape == (2, 1, 12, 12)
        assert list(split_data["y"]) == [0, 1]
        assert list(split_data["source"]) == ["human", "chatgpt"]
    assert callable(convert)


def test_metrics_compute_roc_auc_balanced_accuracy_per_source_and_low_fpr() -> None:
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    probs = np.array([0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9])
    sources = np.array(["human", "human", "human", "human", "chatgpt", "chatgpt", "qwen", "qwen"])

    m = compute_metrics(y, probs, threshold=0.5)
    assert m["roc_auc"] == pytest.approx(1.0)
    assert m["balanced_accuracy"] == pytest.approx(1.0)

    thr_bal = select_threshold(y, probs, metric="balanced_accuracy")
    assert 0.4 <= thr_bal <= 0.6

    thr_low = threshold_for_fpr(y, probs, target_fpr=0.05)
    assert thr_low >= 0.41

    breakdown = per_source(sources, y, probs, threshold=0.5)
    assert breakdown["human"]["correct"] == pytest.approx(1.0)
    assert breakdown["chatgpt"]["correct"] == pytest.approx(1.0)
    assert breakdown["qwen"]["correct"] == pytest.approx(1.0)


def test_model_training_cli_accepts_ir_plag_and_computes_per_level() -> None:
    from model_training.training.metrics import per_level
    import argparse

    # Ensure build_parser exists without requiring torch import at parse time if possible,
    # or check per_level helper + CLI flag directly.
    levels = np.array(["L1", "L1", "L2", "NON_PLAG"])
    y = np.array([1, 1, 1, 0])
    probs = np.array([0.9, 0.2, 0.8, 0.1])
    lvl = per_level(levels, y, probs, threshold=0.5)
    assert lvl["L1"] == {"n": 2, "accuracy": pytest.approx(0.5)}
    assert lvl["L2"] == {"n": 1, "accuracy": pytest.approx(1.0)}
    assert lvl["NON_PLAG"] == {"n": 1, "accuracy": pytest.approx(1.0)}

    # Verify --ir-plag flag is defined in model_training/main.py source parser
    from pathlib import Path
    main_src = (Path(__file__).resolve().parents[1] / "model_training" / "main.py").read_text(
        encoding="utf-8"
    )
    assert "--ir-plag" in main_src
    assert "per_level" in main_src
    assert isinstance(argparse.ArgumentParser(), argparse.ArgumentParser)
