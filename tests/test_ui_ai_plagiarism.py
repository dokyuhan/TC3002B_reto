"""Streamlit AppTest tests for active AI Plagiarism mode controls, caching, and warnings."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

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
                "model_version": "1.0.0-ai-cnn",
                "supported_languages": ["java"],
                "available_models": [
                    {
                        "id": "cnn",
                        "display_name": "AI Code CNN",
                        "model_version": "1.0.0-ai-cnn",
                        "supported_languages": ["java"],
                        "threshold": 0.5,
                        "threshold_low_fpr": 0.68,
                    }
                ],
            },
        },
    }


def _mock_ai_result(input_note: str | None = None) -> dict:
    return {
        "model_used": "cnn",
        "model_version": "1.0.0-ai-cnn",
        "ai_probability": 0.6885,
        "predicted_label": 1,
        "threshold_used": 0.5,
        "operating_mode": "balanced",
        "perplexity": 3.42,
        "ast_tokens": 78,
        "parse_warnings": False,
        "input_note": input_note,
        "state_names": [f"S{i}" for i in range(12)],
        "transition_matrix": [[0.0] * 12 for _ in range(12)],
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
        at.sidebar.selectbox(key="detection_mode_selector").select("AI Plagiarism").run()
        assert mock_post.call_count == 0

        at.sidebar.selectbox(key="ai_source_selector").select("Qwen2.5-Coder 32B").run()
        assert mock_post.call_count == 1
        assert mock_post.call_args.args[0].endswith("/predict/ai_plagiarism")
        assert any("top level type" in md.value for md in at.markdown)
        assert any("statistical signal" in cap.value.lower() for cap in at.caption)

        # Rerunning without input change reuses cached AI prediction
        at.run()
        assert mock_post.call_count == 1
