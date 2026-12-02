"""Paths, task profiles, and hyperparameters for PyTorch CNN training and evaluation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from src.models.registry import TASK_AI_PLAGIARISM, TASK_PAIRWISE_PLAGIARISM

ROOT = Path(__file__).resolve().parents[1]

# Backward compatible pairwise module constants
SEQUENCES_PATH = str(ROOT / "dataset/preprocessed/conplag_v2_sequences.npz")
IR_PLAG_SEQUENCES_PATH = str(ROOT / "dataset/preprocessed/ir_plag_sequences.npz")

PROCESSED_DIR = str(ROOT / "dataset/processed")
TRAIN_PATH = f"{PROCESSED_DIR}/train.npz"
VAL_PATH = f"{PROCESSED_DIR}/val.npz"
TEST_PATH = f"{PROCESSED_DIR}/test.npz"
IR_PLAG_PATH = f"{PROCESSED_DIR}/ir_plag.npz"

CHECKPOINT_PATH = str(ROOT / "model_training/checkpoints/best.pt")
RESULTS_DIR = ROOT / "dataset/results"
HISTORY_PATH = str(RESULTS_DIR / "history.json")
TEST_METRICS_PATH = str(RESULTS_DIR / "test_metrics.json")
IR_PLAG_METRICS_PATH = str(RESULTS_DIR / "ir_plag_metrics.json")
BASELINE_METRICS_PATH = str(RESULTS_DIR / "baseline_metrics.json")

EPOCHS = 100
BATCH_SIZE = 32
LEARNING_RATE = 1e-3
WEIGHT_DECAY = 1e-4
PATIENCE = 15
MIN_DELTA = 1e-3
SEED = 42
DEVICE = "auto"

CONV_CHANNELS = (16, 32)
HIDDEN_DIM = 64
DROPOUT = 0.4
POOL_SIZE = 4

THRESHOLD = 0.5
LOW_FPR_TARGET = 0.05
PREDICT_MAX_SHOW = 10


@dataclass(frozen=True)
class TaskProfile:
    """Task scoped paths, manifest metadata, and training hyperparameters for a CNN task."""

    task: str
    in_channels: int
    n_matrix_channels: int
    symmetric_eval: bool
    sequences_path: str
    processed_dir: str
    checkpoint_path: str
    results_dir: Path
    models_dir: Path
    weights_name: str
    metadata_name: str
    display_name: str
    model_version: str
    strip_boilerplate: bool
    batch_size: int
    patience: int | None
    min_delta: float
    pos_weight: str | float | None
    threshold_override: float | None
    threshold_metric: str
    min_low_fpr_threshold: float
    default_model: str | None
    tfidf_artifact: str | None
    metadata_metrics_key: str
    class_names: tuple[str, str]
    supported_languages: tuple[str, ...] = ("java",)
    low_fpr_target: float = LOW_FPR_TARGET
    ir_plag_sequences_path: str | None = None
    ir_plag_path: str | None = None
    ir_plag_metrics_path: str | None = None
    exclude_train_sources: tuple[str, ...] = ()
    dataset_name: str = ""
    unit: str | None = None
    include_training_metadata: bool = False
    language: str = "java"
    conv_channels: tuple[int, int] = CONV_CHANNELS
    hidden_dim: int = HIDDEN_DIM
    dropout: float = DROPOUT
    weight_decay: float = WEIGHT_DECAY

    @property
    def train_path(self) -> str:
        return f"{self.processed_dir}/train.npz"

    @property
    def val_path(self) -> str:
        return f"{self.processed_dir}/val.npz"

    @property
    def test_path(self) -> str:
        return f"{self.processed_dir}/test.npz"

    @property
    def history_path(self) -> str:
        return str(self.results_dir / "history.json")

    @property
    def test_metrics_path(self) -> str:
        return str(self.results_dir / "test_metrics.json")

    @property
    def baseline_metrics_path(self) -> str:
        return str(self.results_dir / "baseline_metrics.json")

    @property
    def class_names_map(self) -> dict[int, str]:
        return {0: self.class_names[0], 1: self.class_names[1]}


TASK_PROFILES: dict[str, TaskProfile] = {
    TASK_PAIRWISE_PLAGIARISM: TaskProfile(
        task=TASK_PAIRWISE_PLAGIARISM,
        in_channels=3,
        n_matrix_channels=2,
        symmetric_eval=True,
        sequences_path=SEQUENCES_PATH,
        processed_dir=PROCESSED_DIR,
        checkpoint_path=CHECKPOINT_PATH,
        results_dir=RESULTS_DIR,
        models_dir=ROOT / "models" / TASK_PAIRWISE_PLAGIARISM,
        weights_name="cnn_weights.npz",
        metadata_name="cnn_metadata.json",
        display_name="Pairwise CNN",
        model_version="0.2.0-cnn",
        strip_boilerplate=True,
        batch_size=BATCH_SIZE,
        patience=PATIENCE,
        min_delta=MIN_DELTA,
        pos_weight=None,
        threshold_override=THRESHOLD,
        threshold_metric="f1",
        min_low_fpr_threshold=THRESHOLD,
        default_model=None,
        tfidf_artifact="tfidf_baseline.joblib",
        metadata_metrics_key="cnn_metrics",
        class_names=("clean", "plagiarized"),
        ir_plag_sequences_path=IR_PLAG_SEQUENCES_PATH,
        ir_plag_path=IR_PLAG_PATH,
        ir_plag_metrics_path=IR_PLAG_METRICS_PATH,
        dataset_name="ConPlag v2 (Java)",
    ),
    TASK_AI_PLAGIARISM: TaskProfile(
        task=TASK_AI_PLAGIARISM,
        in_channels=1,
        n_matrix_channels=1,
        symmetric_eval=False,
        sequences_path=str(ROOT / "dataset/preprocessed/human_vs_ai_java_sequences.npz"),
        processed_dir=str(ROOT / "dataset/processed/ai_plagiarism/java"),
        checkpoint_path=str(ROOT / "model_training/checkpoints/ai_plagiarism_java_best.pt"),
        results_dir=RESULTS_DIR / "ai_plagiarism" / "java",
        models_dir=ROOT / "models" / TASK_AI_PLAGIARISM,
        weights_name="cnn_java_weights.npz",
        metadata_name="cnn_java_metadata.json",
        display_name="AI Code CNN",
        model_version="2.0.0-ai-cnn",
        strip_boilerplate=False,
        batch_size=64,
        patience=10,
        min_delta=1e-4,
        pos_weight="auto",
        threshold_override=None,
        threshold_metric="balanced_accuracy",
        min_low_fpr_threshold=0.01,
        default_model="cnn",
        tfidf_artifact=None,
        metadata_metrics_key="metrics",
        class_names=("human", "ai"),
        supported_languages=("java",),
        dataset_name="OSS-forge/HumanVsAICode (Java), CC-BY-SA-4.0",
        unit="single_function",
        include_training_metadata=True,
        language="java",
        conv_channels=(32, 64),
        hidden_dim=128,
        dropout=0.1,
        weight_decay=0.0,
    ),
}


def get_task_profile(task: str, language: str = "java") -> TaskProfile:
    """Return the frozen `TaskProfile` for `pairwise_plagiarism` or `ai_plagiarism`."""
    normalized = str(task).strip().lower()
    if normalized not in TASK_PROFILES:
        supported = ", ".join(TASK_PROFILES)
        raise ValueError(f"Unsupported task '{task}'. Supported tasks: {supported}.")
    profile = TASK_PROFILES[normalized]
    if normalized != TASK_AI_PLAGIARISM:
        return profile

    lang = str(language).strip().lower()
    if lang not in ("java", "python"):
        raise ValueError(f"Unsupported AI plagiarism language '{language}'. Supported: java, python.")
    return replace(
        profile,
        language=lang,
        sequences_path=str(ROOT / f"dataset/preprocessed/human_vs_ai_{lang}_sequences.npz"),
        processed_dir=str(ROOT / "dataset/processed/ai_plagiarism" / lang),
        checkpoint_path=str(ROOT / f"model_training/checkpoints/ai_plagiarism_{lang}_best.pt"),
        results_dir=RESULTS_DIR / "ai_plagiarism" / lang,
        weights_name=f"cnn_{lang}_weights.npz",
        metadata_name=f"cnn_{lang}_metadata.json",
        supported_languages=(lang,),
        dataset_name=f"OSS-forge/HumanVsAICode ({lang.title()}), CC-BY-SA-4.0",
    )
