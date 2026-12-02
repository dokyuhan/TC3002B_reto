
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LANGUAGES = ("java", "python")


def configure(language: str) -> None:
    """Apunta datos, resultados y checkpoint al lenguaje elegido; main.py lo llama con --language."""
    if language not in LANGUAGES:
        raise ValueError(f"Lenguaje no soportado: {language!r} (soportados: {LANGUAGES})")
    g = globals()
    g["LANGUAGE"] = language
    g["SEQUENCES_PATH"] = str(ROOT / f"dataset/preprocessed/human_vs_ai_{language}_sequences.npz")
    g["PROCESSED_DIR"] = str(ROOT / f"dataset/processed/{language}")
    for split in ("train", "val", "test"):
        g[f"{split.upper()}_PATH"] = f"{g['PROCESSED_DIR']}/{split}.npz"
    g["CHECKPOINT_PATH"] = str(ROOT / f"model_training/checkpoints/best_{language}.pt")
    g["RESULTS_DIR"] = ROOT / f"dataset/results/{language}"
    g["HISTORY_PATH"] = str(g["RESULTS_DIR"] / "history.json")
    g["TEST_METRICS_PATH"] = str(g["RESULTS_DIR"] / "test_metrics.json")
    g["BASELINE_METRICS_PATH"] = str(g["RESULTS_DIR"] / "baseline_metrics.json")
    g["PREDICT_INPUT_PATH"] = g["TEST_PATH"]

configure("java")


EPOCHS = 100
BATCH_SIZE = 64
LEARNING_RATE = 1e-3
WEIGHT_DECAY = 0.0
PATIENCE = 10
MIN_DELTA = 1e-4
SEED = 42
DEVICE = "auto"
POS_WEIGHT = "auto"
EXCLUDE_TRAIN_SOURCES = ()

CONV_CHANNELS = (32, 64)
HIDDEN_DIM = 128
DROPOUT = 0.1
POOL_SIZE = 4

THRESHOLD = None
LOW_FPR_TARGET = 0.05
PREDICT_MAX_SHOW = 10
