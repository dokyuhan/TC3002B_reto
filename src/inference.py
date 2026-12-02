"""Runtime inference facade: one function in (Java or Python), probability that an AI wrote it out."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import logging
import os
from pathlib import Path
import textwrap
from typing import Literal

import numpy as np

from src.features.markov import sequence_to_transition_matrix
from src.models.cnn_numpy import NumpyCnnClassifier
from src.preprocessing.filters import inspect_java_single_unit, inspect_python_single_unit
from src.preprocessing.parser import parse_to_state_sequence
from src.vocabulary import FUNCTION_NODE_TYPES

logger = logging.getLogger(__name__)

MIN_AST_STATES = 5  # same minimum the training data used
WEIGHTS_PATTERN = "ai_detector_*_weights.npz"

MULTIPLE_FUNCTIONS_MESSAGE = {
    "java": "Multiple methods found. The model scores one method at a time, so paste a single method.",
    "python": "Multiple functions found. The model scores one function at a time, so paste a single function.",
}
NO_FUNCTION_MESSAGE = {
    "java": "No method found. The model was trained on whole methods, so paste a complete method. Check that the selected language (Java) matches your code.",
    "python": "No function found. The model was trained on whole functions, so paste a complete `def`. Check that the selected language (Python) matches your code.",
}


class ModelNotLoadedError(RuntimeError):
    """Raised when inference is requested without loaded model artifacts."""


class InvalidInputError(ValueError):
    """Raised when input source code or language fails domain validation."""


@dataclass(frozen=True)
class LanguageModel:
    """The trained detector for one language and its calibrated thresholds."""

    classifier: NumpyCnnClassifier
    version: str = "unknown"
    threshold: float = 0.5
    threshold_low_fpr: float = 0.5
    state_names: tuple[str, ...] = ()

    @property
    def num_states(self) -> int:
        return len(self.state_names)


@dataclass(frozen=True)
class ModelBundle:
    """All loaded detectors, one per language."""

    models: dict[str, LanguageModel] = field(default_factory=dict)

    @property
    def model_loaded(self) -> bool:
        """True when at least one language model loaded."""
        return bool(self.models)

    @property
    def supported_languages(self) -> tuple[str, ...]:
        """Languages that have a loaded model."""
        return tuple(self.models)

    @property
    def model_version(self) -> str:
        """Version string of the loaded models (a single value when they all agree)."""
        versions = list(dict.fromkeys(m.version for m in self.models.values()))
        return ", ".join(versions) if versions else "unknown"


@dataclass(frozen=True)
class CodeAnalysis:
    """Structured result of analyzing one function."""

    language: str
    ai_probability: float
    predicted_label: int
    threshold_used: float
    operating_mode: str
    ast_tokens: int
    parse_warnings: bool
    input_note: str | None
    state_names: list[str]
    state_share: list[float]
    transition_matrix: list[list[float]]


def resolve_model_dir() -> Path:
    """Resolve the model artifact directory from MODEL_DIR or repository defaults."""
    env_dir = os.getenv("MODEL_DIR")
    if env_dir:
        return Path(env_dir)

    repo_models = Path(__file__).resolve().parents[1] / "models"
    if repo_models.exists():
        return repo_models

    container_models = Path("/app/models")
    if container_models.exists():
        return container_models

    return repo_models


def load_model_bundle(model_dir: Path) -> ModelBundle:
    """Load every `ai_detector_<language>_*` pair found in model_dir without crashing startup."""
    models: dict[str, LanguageModel] = {}
    for weights_path in sorted(model_dir.glob(WEIGHTS_PATTERN)):
        language = weights_path.name[len("ai_detector_") : -len("_weights.npz")]
        meta_path = model_dir / f"ai_detector_{language}_metadata.json"
        try:
            metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            classifier = NumpyCnnClassifier.load(weights_path)
        except Exception as exc:
            logger.warning("Could not load the %s detector from %s: %s", language, model_dir, exc)
            continue
        models[language] = LanguageModel(
            classifier=classifier,
            version=str(metadata.get("model_version", "unknown")),
            threshold=float(metadata.get("threshold", 0.5)),
            threshold_low_fpr=float(metadata.get("threshold_low_fpr", 0.5)),
            state_names=tuple(metadata["state_names"]),
        )

    if not models:
        logger.warning("No detector artifacts found in %s. Starting in degraded mode.", model_dir)
    return ModelBundle(models=models)


def analyze_code(
    bundle: ModelBundle,
    code: str,
    language: str = "java",
    operating_mode: Literal["balanced", "low_fpr"] = "balanced",
) -> CodeAnalysis:
    """Estimate the probability that one function was written by an AI, strictly in memory."""
    if not bundle.model_loaded:
        raise ModelNotLoadedError("Model artifacts not loaded")

    if language not in bundle.models:
        calibrated = ", ".join(bundle.supported_languages) or "none"
        raise InvalidInputError(
            f"Language '{language}' is not calibrated. Calibrated languages: {calibrated}."
        )
    model = bundle.models[language]

    if not code.strip():
        raise InvalidInputError("The code must not be empty.")

    if language == "python":
        code = textwrap.dedent(code).strip("\n")  # code copied out of a class keeps its indentation

    unit = inspect_java_single_unit(code) if language == "java" else inspect_python_single_unit(code)
    if unit.has_empty_body:
        raise InvalidInputError("The function body has no statements. Paste a function with code inside it.")
    if unit.callable_count == 0:
        raise InvalidInputError(NO_FUNCTION_MESSAGE[language])
    if unit.callable_count > 1:
        raise InvalidInputError(MULTIPLE_FUNCTIONS_MESSAGE[language])

    note: str | None = None
    function_source = unit.single_callable_source or code
    if language == "java":
        # The training data are bare methods wrapped in a class so tree-sitter sees a valid compilation unit.
        parsed_source = "class W {\n" + function_source + "\n}"
    else:
        parsed_source = textwrap.dedent(function_source).strip("\n")

    result = parse_to_state_sequence(parsed_source, language=language, state_names=model.state_names)
    if result.has_error:
        syntax_note = (
            f"Syntax errors were found, so only part of the code was analyzed. "
            f"Check that the selected language ({language.title()}) matches your code."
        )
        note = f"{note} {syntax_note}" if note else syntax_note

    if len(result.states) < MIN_AST_STATES:
        raise InvalidInputError(
            f"Insufficient valid AST states (found {len(result.states)}, need at least {MIN_AST_STATES}). "
            "Paste a complete function."
        )

    if model.state_names.index(FUNCTION_NODE_TYPES[language]) not in result.states:
        raise InvalidInputError(NO_FUNCTION_MESSAGE[language])

    matrix = sequence_to_transition_matrix(result.states, num_states=model.num_states)
    probability = model.classifier.predict_one(matrix)
    threshold = model.threshold_low_fpr if operating_mode == "low_fpr" else model.threshold
    counts = np.bincount(np.asarray(result.states), minlength=model.num_states)

    return CodeAnalysis(
        language=language,
        ai_probability=probability,
        predicted_label=int(probability >= threshold),
        threshold_used=float(threshold),
        operating_mode=operating_mode,
        ast_tokens=int(result.token_count),
        parse_warnings=bool(result.has_error),
        input_note=note,
        state_names=list(model.state_names),
        state_share=[float(v) for v in (counts / counts.sum()).tolist()],
        transition_matrix=[[float(v) for v in row] for row in matrix.tolist()],
    )
