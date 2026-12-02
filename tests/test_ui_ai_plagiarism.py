"""Streamlit AppTest tests for active AI Plagiarism mode controls, caching, and warnings."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "ui" / "app.py"


def _mock_response(payload: dict, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.text = str(payload)
    return resp


def _mock_health() -> dict:
    return {
        "status": "ok",
        "model_loaded": True,
        "supported_languages": ["java"],
        "model_version": "0.1.0",
        "default_model": "lgbm",
        "available_models": [
            {
                "id": "lgbm",
                "display_name": "Pairwise LightGBM",
                "model_version": "0.1.0",
                "supported_languages": ["java"],
                "threshold": 0.3555,
                "threshold_low_fpr": 0.5210,
            }
        ],
        "tasks": {
            "pairwise_plagiarism": {
                "model_loaded": True,
                "default_model": "lgbm",
                "model_version": "0.1.0",
                "supported_languages": ["java"],
                "available_models": [
                    {
                        "id": "lgbm",
                        "display_name": "Pairwise LightGBM",
                        "model_version": "0.1.0",
                        "supported_languages": ["java"],
                        "threshold": 0.3555,
                        "threshold_low_fpr": 0.5210,
                    }
                ],
            },
            "ai_plagiarism": {
                "model_loaded": True,
                "default_model": "cnn",
                "model_version": "2.0.0-ai-cnn",
                "supported_languages": ["java", "python"],
                "available_models": [
                    {
                        "id": "cnn",
                        "display_name": "AI Code CNN",
                        "model_version": "2.0.0-ai-cnn",
                        "supported_languages": ["java", "python"],
                        "threshold": 0.51,
                        "threshold_low_fpr": 0.74,
                    }
                ],
            },
        },
    }


def _mock_ai_result(input_note: str | None = None, size: int = 40) -> dict:
    return {
        "model_used": "cnn",
        "model_version": "2.0.0-ai-cnn",
        "ai_probability": 0.6885,
        "predicted_label": 1,
        "threshold_used": 0.51,
        "operating_mode": "balanced",
        "perplexity": 3.42,
        "ast_tokens": 78,
        "parse_warnings": False,
        "input_note": input_note,
        "state_names": [f"S{i}" for i in range(size)],
        "transition_matrix": [[0.0] * size for _ in range(size)],
    }


def test_ai_plagiarism_ui_sample_selection_caching_and_input_note_rendering() -> None:
    """Selecting an AI demo sample runs prediction once, caches across reruns, and shows input_note."""
    with (
        patch("httpx.get", return_value=_mock_response(_mock_health())),
        patch(
            "httpx.post",
            return_value=_mock_response(_mock_ai_result("This input declares a top level type.")),
        ) as mock_post,
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        assert at.session_state["detection_mode_selector"] == "AI Plagiarism"
        assert mock_post.call_count == 0

        at.sidebar.selectbox(key="ai_source_selector").select("Qwen2.5-Coder 32B").run()
        assert mock_post.call_count == 1
        assert mock_post.call_args.args[0].endswith("/predict/ai_plagiarism")
        assert mock_post.call_args.kwargs["json"]["operating_mode"] == "balanced"
        assert any("top level type" in md.value for md in at.markdown)
        captions = [cap.value.lower() for cap in at.caption]
        assert not any("statistical signal" in cap for cap in captions)
        assert not any("expected label" in cap for cap in captions)
        assert not any("getremainingpath" in cap for cap in captions)
        verdict_metrics = [m.value for m in at.metric if m.label == "Verdict"]
        assert verdict_metrics == ["AI"]

        # Rerunning without input change reuses cached AI prediction
        at.run()
        assert mock_post.call_count == 1

        # Switching sensitivity to low_fpr triggers a new prediction with operating_mode="low_fpr"
        at.sidebar.selectbox(key="ai_operating_mode_selector").select("low_fpr").run()
        assert mock_post.call_count == 2
        assert mock_post.call_args.kwargs["json"]["operating_mode"] == "low_fpr"


def test_mode_round_trip_preserves_widget_state_in_both_modes() -> None:
    """Switching between Pairwise and AI modes preserves code, presets, and selections."""
    pair_result = {
        "model_used": "lgbm",
        "model_version": "0.1.0",
        "plagiarism_probability": 0.86,
        "predicted_label": 1,
        "threshold_used": 0.3555,
        "markov_similarity_pct": 95.0,
        "tfidf_cosine_score": 0.22,
        "markov_jsd": 0.05,
        "markov_frobenius": 0.12,
        "perplexity_a": 2.1,
        "perplexity_b": 2.2,
        "ast_tokens_a": 90,
        "ast_tokens_b": 88,
        "parse_warnings_a": False,
        "parse_warnings_b": False,
        "state_names": [f"S{i}" for i in range(12)],
        "transition_delta": [[0.0] * 12 for _ in range(12)],
    }

    def _route_post(url: str, *args, **kwargs):
        if url.endswith("/predict/ai_plagiarism"):
            return _mock_response(_mock_ai_result())
        return _mock_response(pair_result)

    with (
        patch("httpx.get", return_value=_mock_response(_mock_health())),
        patch("httpx.post", side_effect=_route_post),
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        at.sidebar.selectbox(key="detection_mode_selector").select("Pairwise Plagiarism").run()
        at.sidebar.selectbox(key="source_selector").select("ConPlag: Plagiarized (sample)").run()
        saved_code_a = at.session_state["code_a"]
        assert saved_code_a.strip()

        at.sidebar.selectbox(key="detection_mode_selector").select("AI Plagiarism").run()
        at.sidebar.selectbox(key="ai_source_selector").select("Qwen2.5-Coder 32B").run()
        saved_ai_code = at.session_state["ai_plagiarism_code"]
        assert saved_ai_code.strip()

        # Round trip back to Pairwise Plagiarism
        at.sidebar.selectbox(key="detection_mode_selector").select("Pairwise Plagiarism").run()
        assert at.session_state["source_selector"] == "ConPlag: Plagiarized (sample)"
        assert at.session_state["code_a"] == saved_code_a

        # Round trip back to AI Plagiarism
        at.sidebar.selectbox(key="detection_mode_selector").select("AI Plagiarism").run()
        assert at.session_state["ai_source_selector"] == "Qwen2.5-Coder 32B"
        assert at.session_state["ai_plagiarism_code"] == saved_ai_code


def test_ai_plagiarism_transient_error_retries_on_next_rerun() -> None:
    """Transient HTTP 503 does not poison ai_last_predict_key; next rerun retries and succeeds."""
    responses = [
        _mock_response({"detail": "AI plagiarism model artifacts not loaded"}, status_code=503),
        _mock_response(_mock_ai_result(), status_code=200),
    ]
    with (
        patch("httpx.get", return_value=_mock_response(_mock_health())),
        patch("httpx.post", side_effect=responses) as mock_post,
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        at.sidebar.selectbox(key="detection_mode_selector").select("AI Plagiarism").run()
        at.sidebar.selectbox(key="ai_source_selector").select("Qwen2.5-Coder 32B").run()
        assert mock_post.call_count == 1
        assert at.session_state["ai_last_result"] is None

        # Next rerun must retry because failure was not cached
        at.run()
        assert mock_post.call_count == 2
        assert at.session_state["ai_last_result"] is not None


def test_ai_plagiarism_disconnected_backend_shows_waiting_caption() -> None:
    """When backend health fails to connect, AI mode distinguishes waiting from unloaded model."""
    with patch("httpx.get", side_effect=httpx.ConnectError("Connection refused")):
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        at.sidebar.selectbox(key="detection_mode_selector").select("AI Plagiarism").run()
        captions = [cap.value for cap in at.caption]
        assert any("Waiting for backend API connection" in cap for cap in captions)
        assert not any("No AI plagiarism model is loaded yet." in cap for cap in captions)


def test_ai_plagiarism_language_switch_to_python_loads_python_samples_and_40x40_heatmap() -> None:
    """Switching AI Language to python updates demo samples and renders 40x40 heatmap."""
    with (
        patch("httpx.get", return_value=_mock_response(_mock_health())),
        patch("httpx.post", return_value=_mock_response(_mock_ai_result(size=40))) as mock_post,
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
        at.sidebar.selectbox(key="detection_mode_selector").select("AI Plagiarism").run()
        at.sidebar.selectbox(key="ai_source_selector").select("Qwen2.5-Coder 32B").run()
        assert "List<String> tokens" in at.session_state["ai_plagiarism_code"]

        at.sidebar.selectbox(key="ai_language_selector").select("python").run()
        assert "def _summarize_peaks" in at.session_state["ai_plagiarism_code"]
        assert mock_post.call_count == 2
        assert mock_post.call_args.kwargs["json"]["language"] == "python"
        assert at.session_state["ai_cached_heatmap_png"] is not None
