"""Unit and integration tests for the AI-code detector inference service (Java and Python)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
import numpy as np
import pytest

from src.api.main import app

REPO_MODELS = Path(__file__).resolve().parents[1] / "models"

JAVA_METHOD = """
public static int sumEven(int n) {
    int total = 0;
    for (int i = 0; i < n; i++) {
        if (i % 2 == 0) {
            total += i;
        }
    }
    return total;
}
"""

JAVA_OTHER_METHOD = """
protected String join(List<String> parts) {
    StringBuilder sb = new StringBuilder();
    for (String p : parts) {
        sb.append(p);
        sb.append("/");
    }
    return sb.toString();
}
"""

JAVA_FULL_CLASS = """
public class Summer {
    public static int sumEven(int n) {
        int total = 0;
        for (int i = 0; i < n; i++) { total += i; }
        return total;
    }
}
"""

JAVA_FULL_CLASS_METHOD = """
public static int sumEven(int n) {
    int total = 0;
    for (int i = 0; i < n; i++) { total += i; }
    return total;
}
"""

JAVA_PARTIAL_SYNTAX_ERROR = """
public static int broken(int n) {
    int total = 0
    for (int i = 0; i < n; i++) {
        total += i;
    }
    return total;
"""

PYTHON_FUNCTION = """
def sum_even(n):
    total = 0
    for i in range(n):
        if i % 2 == 0:
            total += i
    return total
"""

PYTHON_OTHER_FUNCTION = """
def join_parts(parts):
    out = []
    for p in parts:
        out.append(p)
        out.append("/")
    return "".join(out)
"""

PYTHON_WITH_DOCSTRING_AND_COMMENTS = """
def sum_even(n):
    \"\"\"Add the even numbers below n.\"\"\"
    total = 0  # running total
    for i in range(n):
        if i % 2 == 0:
            total += i
    return total
"""

PYTHON_WITH_IMPORT = """
import math

def sum_even(n):
    total = 0
    for i in range(n):
        if i % 2 == 0:
            total += i
    return total
"""

EXPECTED_PREDICT_KEYS = {
    "language",
    "ai_probability",
    "predicted_label",
    "threshold_used",
    "operating_mode",
    "ast_tokens",
    "parse_warnings",
    "input_note",
    "state_names",
    "state_share",
    "transition_matrix",
}


def _random_weights(seed: int = 42) -> dict[str, np.ndarray]:
    """Random weights with the shapes of the trained network."""
    rng = np.random.default_rng(seed)
    shapes = {
        "conv1_w": (16, 1, 3, 3), "conv1_b": (16,),
        "conv2_w": (32, 16, 3, 3), "conv2_b": (32,),
        "fc1_w": (64, 32 * 4 * 4), "fc1_b": (64,),
        "fc2_w": (1, 64), "fc2_b": (1,),
    }
    return {k: rng.normal(0.0, 0.1, size=s).astype(np.float32) for k, s in shapes.items()}


TEST_STATES = (
    "method_declaration", "function_definition", "identifier", "method_invocation", "call",
    "return_statement", "if_statement", "assignment", "local_variable_declaration", "OTHER",
)
NUM_STATES = len(TEST_STATES)


def _write_model(directory: Path, language: str, version: str, seed: int) -> None:
    """Write a random-weight CNN and its metadata for one language."""
    np.savez(
        directory / f"ai_detector_{language}_weights.npz",
        **_random_weights(seed),
        n_states=np.int64(NUM_STATES),
        pool_size=np.int64(4),
    )
    metadata = {
        "model_version": version,
        "language": language,
        "num_states": NUM_STATES,
        "state_names": list(TEST_STATES),
        "threshold": 0.35,
        "threshold_low_fpr": 0.65,
    }
    (directory / f"ai_detector_{language}_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")


@pytest.fixture()
def synthetic_model_dir(tmp_path: Path) -> Path:
    """Create random-weight detectors for Java and Python in tmp_path."""
    _write_model(tmp_path, "java", "0.0.0-test", seed=1)
    _write_model(tmp_path, "python", "0.0.0-test", seed=2)
    return tmp_path


def test_health_with_loaded_model(synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """GET /health reports healthy status and calibrated metadata when artifacts load."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model_loaded": True,
        "supported_languages": ["java", "python"],
        "model_version": "0.0.0-test",
    }


def test_predict_schema_matrix_and_thresholds(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /predict returns the full schema, a valid 40x40 matrix, and respects operating_mode thresholds."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        balanced = client.post("/predict", json={"code": JAVA_METHOD, "operating_mode": "balanced"})
        low_fpr = client.post("/predict", json={"code": JAVA_METHOD, "operating_mode": "low_fpr"})

    assert balanced.status_code == 200 and low_fpr.status_code == 200
    body, body_low = balanced.json(), low_fpr.json()

    assert set(body) == EXPECTED_PREDICT_KEYS
    assert body["language"] == "java"
    assert 0.0 <= body["ai_probability"] <= 1.0
    assert body["threshold_used"] == pytest.approx(0.35)
    assert body_low["threshold_used"] == pytest.approx(0.65)
    assert body["ai_probability"] == pytest.approx(body_low["ai_probability"])
    assert body["predicted_label"] == int(body["ai_probability"] >= 0.35)
    assert body_low["predicted_label"] == int(body_low["ai_probability"] >= 0.65)
    assert body["operating_mode"] == "balanced" and body_low["operating_mode"] == "low_fpr"

    assert body["ast_tokens"] >= 5
    assert body["parse_warnings"] is False
    assert body["input_note"] is None
    assert body["state_names"] == list(TEST_STATES)
    assert sum(body["state_share"]) == pytest.approx(1.0)
    matrix = np.array(body["transition_matrix"])
    assert matrix.shape == (NUM_STATES, NUM_STATES)
    row_sums = matrix.sum(axis=1)
    assert np.all(np.isclose(row_sums, 1.0, atol=1e-5) | np.isclose(row_sums, 0.0, atol=1e-6))


def test_predict_is_deterministic_and_input_dependent(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same code gives the same probability; different code gives a different one."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        first = client.post("/predict", json={"code": JAVA_METHOD}).json()
        again = client.post("/predict", json={"code": JAVA_METHOD}).json()
        other = client.post("/predict", json={"code": JAVA_OTHER_METHOD}).json()

    assert first["ai_probability"] == again["ai_probability"]
    assert first["ai_probability"] != other["ai_probability"]


def test_predict_comments_and_formatting_are_ignored(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Comments and whitespace do not change the result (the model only sees the AST structure)."""
    commented = JAVA_METHOD.replace("int total = 0;", "// accumulate\n    int total   =   0;  /* start */")
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        plain = client.post("/predict", json={"code": JAVA_METHOD}).json()
        noisy = client.post("/predict", json={"code": commented}).json()

    assert plain["ai_probability"] == pytest.approx(noisy["ai_probability"])


def test_predict_class_with_one_method_scores_that_method(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A class that holds a single method is accepted, and the method inside it is what gets scored."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        wrapped = client.post("/predict", json={"code": JAVA_FULL_CLASS})
        bare = client.post("/predict", json={"code": JAVA_FULL_CLASS_METHOD})

    assert wrapped.status_code == 200
    assert wrapped.json()["input_note"] is None
    assert wrapped.json()["ai_probability"] == pytest.approx(bare.json()["ai_probability"])


def test_predict_several_methods_returns_422(synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The model scores one function at a time, so a class with several methods is refused."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        java = client.post("/predict", json={"code": JAVA_METHOD + JAVA_OTHER_METHOD})
        python = client.post("/predict", json={"code": PYTHON_FUNCTION + PYTHON_OTHER_FUNCTION, "language": "python"})

    assert java.status_code == 422
    assert "Multiple methods" in java.json()["detail"]
    assert python.status_code == 422
    assert "Multiple functions" in python.json()["detail"]


def test_predict_partial_syntax_error_returns_200_with_warning(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Partial syntax error with enough recovered AST states returns 200 and flags parse_warnings."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": JAVA_PARTIAL_SYNTAX_ERROR})

    assert response.status_code == 200
    body = response.json()
    assert body["parse_warnings"] is True
    assert "Syntax errors were found" in body["input_note"]


@pytest.mark.parametrize("code", ["", "   \n\t  "])
def test_predict_blank_input_returns_422(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch, code: str
) -> None:
    """Blank or whitespace-only source code returns HTTP 422."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": code})

    assert response.status_code == 422


def test_predict_too_few_ast_states_returns_422(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Inputs yielding fewer AST states than the model needs return HTTP 422."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": "def f():\n    return 1", "language": "python"})

    assert response.status_code == 422
    assert "Insufficient valid AST states" in response.json()["detail"]


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("int x = 1;", "No method found"),
        ("void f() { }", "no statements"),
        ("void f() {\n  // TODO\n}", "no statements"),
    ],
)
def test_predict_rejects_inputs_that_are_not_real_methods(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch, code: str, message: str
) -> None:
    """Fields and empty-body stubs were excluded from training, so the API refuses them instead of guessing."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": code})

    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_predict_python_schema_and_thresholds(synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A Python function is analyzed with the Python model and returns the same schema."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": PYTHON_FUNCTION, "language": "python"})
        low = client.post(
            "/predict", json={"code": PYTHON_FUNCTION, "language": "python", "operating_mode": "low_fpr"}
        )

    assert response.status_code == 200 and low.status_code == 200
    body = response.json()
    assert set(body) == EXPECTED_PREDICT_KEYS
    assert body["language"] == "python"
    assert 0.0 <= body["ai_probability"] <= 1.0
    assert body["threshold_used"] == pytest.approx(0.35)
    assert low.json()["threshold_used"] == pytest.approx(0.65)
    assert body["input_note"] is None
    assert np.array(body["transition_matrix"]).shape == (NUM_STATES, NUM_STATES)


def test_each_language_uses_its_own_model(synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Different weights per language: the Java and Python models are not interchangeable."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        py = client.post("/predict", json={"code": PYTHON_FUNCTION, "language": "python"}).json()
        other = client.post("/predict", json={"code": PYTHON_OTHER_FUNCTION, "language": "python"}).json()

    assert py["ai_probability"] != other["ai_probability"]


def test_python_docstrings_comments_and_formatting_are_ignored(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Docstrings and comments do not change the Python result (AI code has many more of them)."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        plain = client.post("/predict", json={"code": PYTHON_FUNCTION, "language": "python"}).json()
        noisy = client.post("/predict", json={"code": PYTHON_WITH_DOCSTRING_AND_COMMENTS, "language": "python"}).json()

    assert plain["ai_probability"] == pytest.approx(noisy["ai_probability"])


def test_python_indented_function_is_dedented(synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A method copied out of a class (still indented) is accepted and gives the same result."""
    indented = "\n".join("    " + line if line else line for line in PYTHON_FUNCTION.split("\n"))
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        plain = client.post("/predict", json={"code": PYTHON_FUNCTION, "language": "python"}).json()
        moved = client.post("/predict", json={"code": indented, "language": "python"})

    assert moved.status_code == 200
    assert moved.json()["ai_probability"] == pytest.approx(plain["ai_probability"])


def test_python_imports_around_the_function_are_ignored(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the function is scored, so imports around it change nothing."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        with_import = client.post("/predict", json={"code": PYTHON_WITH_IMPORT, "language": "python"})
        bare = client.post("/predict", json={"code": PYTHON_WITH_IMPORT.split("\n\n", 1)[1], "language": "python"})

    assert with_import.status_code == 200
    assert with_import.json()["input_note"] is None
    assert with_import.json()["ai_probability"] == pytest.approx(bare.json()["ai_probability"])


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("def f():\n    pass", "no statements"),
        ("def f():\n    ...", "no statements"),
        ('def f():\n    """Only a docstring."""', "no statements"),
        ("def f():\n    raise NotImplementedError", "no statements"),
        ("x = 1\ny = 2\nz = x + y\nprint(z)\nw = z * 2", "No function found"),
    ],
)
def test_predict_python_rejects_stubs_and_non_functions(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch, code: str, message: str
) -> None:
    """Stubs and code with no function were excluded from training, so the API refuses them."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": code, "language": "python"})

    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_language_without_a_model_returns_422(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """If only the Java model exists, a Python request is refused with the list of calibrated languages."""
    _write_model(tmp_path, "java", "0.0.0-test", seed=1)
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    with TestClient(app) as client:
        health = client.get("/health").json()
        response = client.post("/predict", json={"code": PYTHON_FUNCTION, "language": "python"})

    assert health["supported_languages"] == ["java"]
    assert response.status_code == 422
    assert "Calibrated languages: java" in response.json()["detail"]


def test_unknown_language_is_rejected_by_validation(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A language that is not Java or Python fails request validation."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        response = client.post("/predict", json={"code": "int x;", "language": "cpp"})

    assert response.status_code == 422


def test_missing_model_artifacts_health_and_predict_503(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing model artifacts keep /health alive with model_loaded=False and return 503 on /predict."""
    monkeypatch.setenv("MODEL_DIR", str(tmp_path))
    with TestClient(app) as client:
        health_resp = client.get("/health")
        predict_resp = client.post("/predict", json={"code": JAVA_METHOD})

    assert health_resp.status_code == 200
    assert health_resp.json()["model_loaded"] is False
    assert health_resp.json()["supported_languages"] == []
    assert predict_resp.status_code == 503
    assert "Model artifacts not loaded" in predict_resp.json()["detail"]


@pytest.mark.skipif(
    not list(REPO_MODELS.glob("ai_detector_*_weights.npz")), reason="trained detectors not exported"
)
def test_real_exported_models_serve_predictions(monkeypatch: pytest.MonkeyPatch) -> None:
    """The committed models/ directory loads every exported detector and answers /predict for each."""
    samples = {"java": JAVA_METHOD, "python": PYTHON_FUNCTION}
    monkeypatch.setenv("MODEL_DIR", str(REPO_MODELS))
    with TestClient(app) as client:
        health = client.get("/health").json()
        assert health["model_loaded"] is True
        assert health["supported_languages"], "no language loaded"
        for language in health["supported_languages"]:
            body = client.post("/predict", json={"code": samples[language], "language": language}).json()
            assert body["language"] == language
            assert 0.0 <= body["ai_probability"] <= 1.0
            assert 0.0 < body["threshold_used"] < 1.0


def test_code_pasted_under_the_wrong_language_is_rejected(
    synthetic_model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Python code sent as Java has no Java method in it, so it is refused with a hint about the language."""
    monkeypatch.setenv("MODEL_DIR", str(synthetic_model_dir))
    with TestClient(app) as client:
        wrong_java = client.post("/predict", json={"code": PYTHON_FUNCTION, "language": "java"})
        wrong_python = client.post("/predict", json={"code": JAVA_METHOD, "language": "python"})

    assert wrong_java.status_code == 422
    assert "selected language (Java)" in str(wrong_java.json()["detail"])
    assert wrong_python.status_code == 422
    assert "selected language (Python)" in str(wrong_python.json()["detail"])

