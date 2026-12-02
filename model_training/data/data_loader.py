"""Split loading, source filtering, and PyTorch DataLoader builders for CNN training."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from model_training.data.features import validate_features

if TYPE_CHECKING:
    from torch.utils.data import DataLoader

    from model_training.config import TaskProfile


def _load_npz(path: Path) -> dict[str, np.ndarray]:
    """Read an `.npz` split containing `X`, `y`, and optional `group`, `source`, or `levels`."""
    with np.load(path) as f:
        missing = {"X", "y"} - set(f.files)
        if missing:
            raise KeyError(f"{path} is missing required keys {sorted(missing)} (found {f.files})")
        data = {"X": f["X"], "y": f["y"]}
        for optional_key in ("group", "source", "levels"):
            if optional_key in f.files:
                data[optional_key] = f[optional_key]
    return data


_LOADERS = {".npz": _load_npz}


def load_split(
    path: str | Path,
    *,
    expected_channels: int | None = None,
    n_matrix_channels: int | None = None,
) -> dict[str, np.ndarray]:
    """Load and validate a split, returning float32 `X`, int64 `y`, and optional metadata."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    loader = _LOADERS.get(path.suffix)
    if loader is None:
        raise ValueError(f"Unsupported format: '{path.suffix}' (supported: {sorted(_LOADERS)})")
    data = loader(path)

    X, y = data["X"], np.asarray(data["y"])
    validate_features(
        X,
        expected_channels=expected_channels,
        n_matrix_channels=n_matrix_channels,
    )
    if y.shape != (len(X),):
        raise ValueError(f"y must have shape ({len(X)},), got {y.shape}")
    if not np.isin(y, (0, 1)).all():
        raise ValueError("y must contain only binary labels 0 and 1")
    data["X"] = X.astype(np.float32)
    data["y"] = y.astype(np.int64)
    return data


def exclude_sources(
    data: dict[str, np.ndarray],
    excluded: tuple[str, ...],
) -> dict[str, np.ndarray]:
    """Filter out samples whose `source` matches `excluded` for leave one generator out checks."""
    if not excluded or "source" not in data:
        return data
    mask = ~np.isin(data["source"], excluded)
    return {k: v[mask] for k, v in data.items()}


def load_task_split(
    profile: TaskProfile,
    path: str | Path,
    *,
    apply_source_exclusions: bool = False,
) -> dict[str, np.ndarray]:
    """Load and validate a split using `profile` channel rules and optional source exclusions."""
    data = load_split(
        path,
        expected_channels=profile.in_channels,
        n_matrix_channels=profile.n_matrix_channels,
    )
    if apply_source_exclusions:
        return exclude_sources(data, profile.exclude_train_sources)
    return data


def get_data_info(X: np.ndarray) -> dict[str, int]:
    """Extract `in_channels` and `n_states` from tensor shape `(N, C, K, K)`."""
    return {"in_channels": int(X.shape[1]), "n_states": int(X.shape[2])}


def make_dataloader(
    data: dict[str, np.ndarray],
    batch_size: int = 64,
    shuffle: bool = False,
    seed: int | None = None,
) -> DataLoader:
    """Create a reproducible PyTorch `DataLoader` from a validated split dictionary."""
    import torch
    from torch.utils.data import DataLoader

    from model_training.data.dataset import PlagiarismDataset

    generator = None
    if shuffle and seed is not None:
        generator = torch.Generator().manual_seed(seed)
    return DataLoader(
        PlagiarismDataset(data["X"], data["y"]),
        batch_size=batch_size,
        shuffle=shuffle,
        generator=generator,
    )
