"""Unit tests for the multi model registry, invariant validation, and failure policies."""

from __future__ import annotations

import json
from pathlib import Path
import shutil

import joblib
import pytest

from src.inference import InvalidInputError, analyze_pair, load_model_bundle
from src.models.classifier import PairwisePlagiarismClassifier
from src.models.registry import ensure_manifest_entry, write_model_metadata
from src.vocabulary import NUM_STATES

REPO_MODELS = Path(__file__).resolve().parents[1] / "models" / "pairwise_plagiarism"

JAVA_A = """
public class A {
    public static int f(int n) {
        int s = 0;
        for (int i = 0; i < n; i++) { s += i; }
        return s;
    }
}
"""
JAVA_B = """
public class B {
    public static int g(int m) {
        int t = 0;
        for (int j = 0; j < m; j++) { t += j; }
        return t;
    }
}
"""


def _copy_repo_models(tmp_path: Path) -> Path:
    dest = tmp_path / "models"
    shutil.copytree(REPO_MODELS, dest)
    return dest


def test_fail_closed_when_default_model_missing(tmp_path: Path) -> None:
    """Missing default model artifact forces degraded startup (model_loaded=False)."""
    model_dir = _copy_repo_models(tmp_path)
    (model_dir / "plagiarism_lgbm.joblib").unlink()
    bundle = load_model_bundle(model_dir)
    assert bundle.model_loaded is False
    assert bundle.models == {}


def test_optional_non_default_model_failure_degrades_gracefully(tmp_path: Path) -> None:
    """Missing optional non default model is omitted while default model keeps serving."""
    model_dir = _copy_repo_models(tmp_path)
    (model_dir / "cnn_weights.npz").unlink()
    bundle = load_model_bundle(model_dir)
    assert bundle.model_loaded is True
    assert bundle.default_model == "lgbm"
    assert list(bundle.models.keys()) == ["lgbm"]

    with pytest.raises(InvalidInputError, match="Unknown model"):
        analyze_pair(bundle, JAVA_A, JAVA_B, model_id="cnn")


def test_manifest_and_metadata_invariant_validation(tmp_path: Path) -> None:
    """Invalid num_states, thresholds, smoothing alphas, language lists, and unfitted LGBM fail closed."""
    bad_states = _copy_repo_models(tmp_path / "states")
    manifest = json.loads((bad_states / "manifest.json").read_text(encoding="utf-8"))
    manifest["num_states"] = NUM_STATES - 1
    (bad_states / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert load_model_bundle(bad_states).model_loaded is False

    bad_langs = _copy_repo_models(tmp_path / "langs")
    lgbm_meta = json.loads((bad_langs / "lgbm_metadata.json").read_text(encoding="utf-8"))
    lgbm_meta["supported_languages"] = "java"
    write_model_metadata(bad_langs / "lgbm_metadata.json", lgbm_meta)
    assert load_model_bundle(bad_langs).model_loaded is False

    bad_thr = _copy_repo_models(tmp_path / "thr")
    lgbm_meta = json.loads((bad_thr / "lgbm_metadata.json").read_text(encoding="utf-8"))
    lgbm_meta["threshold"] = 1.5
    write_model_metadata(bad_thr / "lgbm_metadata.json", lgbm_meta)
    assert load_model_bundle(bad_thr).model_loaded is False

    bad_alpha = _copy_repo_models(tmp_path / "alpha")
    lgbm_meta = json.loads((bad_alpha / "lgbm_metadata.json").read_text(encoding="utf-8"))
    lgbm_meta["smoothing_alpha"] = -0.1
    write_model_metadata(bad_alpha / "lgbm_metadata.json", lgbm_meta)
    assert load_model_bundle(bad_alpha).model_loaded is False

    unfitted = _copy_repo_models(tmp_path / "unfitted")
    joblib.dump(PairwisePlagiarismClassifier(), unfitted / "plagiarism_lgbm.joblib")
    assert load_model_bundle(unfitted).model_loaded is False


def test_ensure_manifest_entry_preserves_siblings_and_detects_state_conflict(
    tmp_path: Path,
) -> None:
    """ensure_manifest_entry preserves sibling models and rejects conflicting num_states."""
    ensure_manifest_entry(
        tmp_path,
        model_id="lgbm",
        metadata_filename="lgbm_metadata.json",
        num_states=NUM_STATES,
        default_model="lgbm",
    )
    ensure_manifest_entry(
        tmp_path,
        model_id="cnn",
        metadata_filename="cnn_metadata.json",
        num_states=NUM_STATES,
    )
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["default_model"] == "lgbm"
    assert manifest["models"] == {
        "lgbm": "lgbm_metadata.json",
        "cnn": "cnn_metadata.json",
    }

    with pytest.raises(ValueError, match="conflicts"):
        ensure_manifest_entry(
            tmp_path,
            model_id="cnn",
            metadata_filename="cnn_metadata.json",
            num_states=NUM_STATES + 1,
        )


def test_channel_mismatch_fails_closed_for_both_tasks(tmp_path: Path) -> None:
    """Loading 3 channel weights for ai_plagiarism or 1 channel weights for pairwise fails closed."""
    import numpy as np
    from src.inference import load_ai_plagiarism_bundle
    from src.models.registry import TASK_AI_PLAGIARISM

    rng = np.random.default_rng(1)

    def _write_cnn(path: Path, in_channels: int) -> None:
        shapes = {
            "conv1_w": (16, in_channels, 3, 3), "conv1_b": (16,),
            "conv2_w": (32, 16, 3, 3), "conv2_b": (32,),
            "fc1_w": (64, 32 * 4 * 4), "fc1_b": (64,),
            "fc2_w": (1, 64), "fc2_b": (1,),
        }
        weights = {k: rng.normal(0.0, 0.1, size=s).astype(np.float32) for k, s in shapes.items()}
        np.savez(path, **weights, n_states=np.int64(NUM_STATES), pool_size=np.int64(4))

    ai_dir = tmp_path / "ai_wrong_channels"
    ai_dir.mkdir()
    _write_cnn(ai_dir / "cnn_weights.npz", in_channels=3)
    write_model_metadata(
        ai_dir / "cnn_metadata.json",
        {
            "task": TASK_AI_PLAGIARISM,
            "kind": "cnn",
            "display_name": "AI Code CNN",
            "artifact": "cnn_weights.npz",
            "model_version": "1.0.0-ai-test",
            "threshold": 0.5,
            "threshold_low_fpr": 0.68,
            "smoothing_alpha": 0.0,
            "num_states": NUM_STATES,
            "strip_boilerplate": False,
            "supported_languages": ["java"],
        },
    )
    ensure_manifest_entry(
        ai_dir,
        model_id="cnn",
        metadata_filename="cnn_metadata.json",
        task=TASK_AI_PLAGIARISM,
        num_states=NUM_STATES,
        default_model="cnn",
        tfidf_artifact=None,
    )
    assert load_ai_plagiarism_bundle(ai_dir).model_loaded is False

    pair_dir = _copy_repo_models(tmp_path / "pair_wrong_channels")
    _write_cnn(pair_dir / "cnn_weights.npz", in_channels=1)
    manifest = json.loads((pair_dir / "manifest.json").read_text(encoding="utf-8"))
    manifest["default_model"] = "cnn"
    (pair_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert load_model_bundle(pair_dir).model_loaded is False


def test_real_ai_plagiarism_bundle_loads_and_scores_single_function() -> None:
    """Committed models/ai_plagiarism loads the 1 channel CNN and scores a single function."""
    import numpy as np
    from src.features.markov import sequence_to_transition_matrix
    from src.inference import load_ai_plagiarism_bundle
    from src.models.ai_plagiarism import SingleFileFeatures

    repo_root_models = REPO_MODELS.parent
    bundle = load_ai_plagiarism_bundle(repo_root_models)
    assert bundle.model_loaded is True
    assert bundle.default_model == "cnn"
    assert bundle.num_states == 40
    assert "cnn" in bundle.models
    assert bundle.models["cnn"].supported_languages == ("java", "python")

    states = np.array([1, 2, 3, 4, 5, 6, 7, 8], dtype=np.int32)
    mat = sequence_to_transition_matrix(states, num_states=bundle.num_states, smoothing_alpha=0.01)
    for lang in ("java", "python"):
        features = SingleFileFeatures(
            states=states,
            norm_code="int f(int x) { return x + 1; }",
            num_states=bundle.num_states,
            transition_matrix=mat,
            perplexity=2.0,
            language=lang,
        )
        prob = bundle.models["cnn"].scorer.predict_proba(features)
        assert 0.0 <= prob <= 1.0
