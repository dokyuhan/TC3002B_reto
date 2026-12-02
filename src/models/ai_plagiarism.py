"""Single file AI plagiarism scorer protocol and task isolated loader."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from src.features.markov import sequence_to_transition_matrix
from src.models.cnn_numpy import NumpyCnnClassifier
from src.models.registry import (
    DIAGNOSTIC_SMOOTHING_ALPHA,
    TASK_AI_PLAGIARISM,
    LoadedModelBase,
    ModelSpec,
    load_validated_model_spec,
    validate_cnn_scorer_args,
)


@dataclass(frozen=True)
class SingleFileFeatures:
    """Extracted single file AST and normalized source features for AI plagiarism scoring."""

    states: np.ndarray
    norm_code: str
    num_states: int
    transition_matrix: np.ndarray
    perplexity: float
    diagnostic_smoothing_alpha: float = DIAGNOSTIC_SMOOTHING_ALPHA


class AiPlagiarismScorer(Protocol):
    """Protocol implemented by runtime single file AI plagiarism classifiers."""

    def predict_proba(self, features: SingleFileFeatures) -> float:
        """Return probability in `[0.0, 1.0]` that the submission is AI generated."""


@dataclass(frozen=True)
class LoadedAiPlagiarismModel(LoadedModelBase):
    """Loaded single file AI plagiarism scorer composed with its validated `ModelSpec`."""

    scorer: AiPlagiarismScorer


class CnnAiPlagiarismScorer:
    """Adapter exposing a 1 channel `NumpyCnnClassifier` through `AiPlagiarismScorer`."""

    def __init__(
        self,
        classifier: NumpyCnnClassifier,
        num_states: int,
        smoothing_alpha: float = 0.0,
    ) -> None:
        self.smoothing_alpha = validate_cnn_scorer_args(
            classifier,
            expected_in_channels=1,
            num_states=num_states,
            smoothing_alpha=smoothing_alpha,
            task_label="AI plagiarism CNN",
        )
        self.classifier = classifier
        self.num_states = int(num_states)

    def predict_proba(self, features: SingleFileFeatures) -> float:
        """Score a single code unit using its configured Markov transition matrix."""
        if abs(self.smoothing_alpha - features.diagnostic_smoothing_alpha) < 1e-12:
            matrix = features.transition_matrix
        else:
            matrix = sequence_to_transition_matrix(
                features.states,
                num_states=self.num_states,
                smoothing_alpha=self.smoothing_alpha,
            )
        return float(self.classifier.predict_one(matrix))


AiPlagiarismScorerLoader = Callable[[Path, ModelSpec], AiPlagiarismScorer]
_AI_PLAGIARISM_LOADERS: dict[str, AiPlagiarismScorerLoader] = {}


def register_ai_plagiarism_loader(kind: str, loader: AiPlagiarismScorerLoader) -> None:
    """Register a loader function for a single file `ai_plagiarism` model kind."""
    _AI_PLAGIARISM_LOADERS[str(kind).strip().lower()] = loader


def _load_cnn_ai_plagiarism_scorer(artifact_path: Path, spec: ModelSpec) -> AiPlagiarismScorer:
    classifier = NumpyCnnClassifier.load(artifact_path, expected_in_channels=1)
    return CnnAiPlagiarismScorer(
        classifier=classifier,
        num_states=spec.num_states,
        smoothing_alpha=spec.smoothing_alpha,
    )


register_ai_plagiarism_loader("cnn", _load_cnn_ai_plagiarism_scorer)


def load_ai_plagiarism_scorer(model_dir: Path, spec: ModelSpec) -> AiPlagiarismScorer:
    """Load and validate an `ai_plagiarism` artifact through the registered kind loader."""
    if spec.task != TASK_AI_PLAGIARISM:
        raise ValueError(
            f"AI plagiarism loader rejected model '{spec.model_id}' for task '{spec.task}'."
        )

    artifact_path = model_dir / spec.artifact
    if not artifact_path.is_file():
        raise FileNotFoundError(f"Missing artifact {artifact_path} for model '{spec.model_id}'")

    loader = _AI_PLAGIARISM_LOADERS.get(spec.kind)
    if loader is None:
        raise ValueError(
            f"Unsupported ai_plagiarism model kind '{spec.kind}' for model '{spec.model_id}'."
        )
    return loader(artifact_path, spec)


def load_registered_ai_plagiarism_model(
    model_dir: Path,
    model_id: str,
    metadata_filename: str,
    expected_num_states: int,
) -> LoadedAiPlagiarismModel:
    """Load metadata and artifact for one registered `ai_plagiarism` model."""
    spec = load_validated_model_spec(
        model_dir=model_dir,
        model_id=model_id,
        metadata_filename=metadata_filename,
        expected_task=TASK_AI_PLAGIARISM,
        expected_num_states=expected_num_states,
    )
    scorer = load_ai_plagiarism_scorer(model_dir=model_dir, spec=spec)
    return LoadedAiPlagiarismModel(spec=spec, scorer=scorer)
