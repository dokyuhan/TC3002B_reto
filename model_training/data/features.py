"""Feature tensor validation for single file and pairwise Markov transition matrices."""

from __future__ import annotations

import numpy as np

from src.vocabulary import DEFAULT_AST_STATES

PAIRWISE_INPUT_SPEC = {
    "normalization": "row_normalized",
    "smoothing_alpha": 0.0,
    "channels": ["P_A", "P_B", "P_A - P_B"],
    "state_order": list(DEFAULT_AST_STATES),
}

AI_PLAGIARISM_INPUT_SPEC = {
    "normalization": "row_normalized",
    "smoothing_alpha": 0.0,
    "channels": ["P"],
    "state_order": list(DEFAULT_AST_STATES),
}

INPUT_SPEC = PAIRWISE_INPUT_SPEC
N_MATRIX_CHANNELS = 2
EXPECTED_CHANNELS = 3


def validate_transition_matrices(P: np.ndarray, atol: float = 1e-4) -> None:
    """Validate that `(..., K, K)` transition matrices are finite, in `[0, 1]`, and row sum to 0 or 1."""
    P = np.asarray(P, dtype=np.float64)
    if not np.isfinite(P).all():
        raise ValueError("Transition matrices contain NaN or infinite values")
    if P.size == 0:
        return
    if P.min() < -atol or P.max() > 1 + atol:
        raise ValueError(f"Transition values outside [0, 1]: min={P.min():.4f}, max={P.max():.4f}")
    sums = P.sum(axis=-1)
    ok = (np.abs(sums - 1.0) <= atol) | (np.abs(sums) <= atol)
    if not ok.all():
        raise ValueError(f"{(~ok).sum()} rows do not sum to 0 or 1 within tolerance")


def validate_features(
    X: np.ndarray,
    atol: float = 1e-4,
    *,
    expected_channels: int | None = None,
    n_matrix_channels: int | None = None,
) -> None:
    """Validate `(N, C, K, K)` CNN tensors for 1 channel (`[P]`) or 3 channel (`[P_A, P_B, P_A - P_B]`)."""
    X = np.asarray(X)
    if X.ndim != 4:
        raise ValueError(f"X must be 4D (N, C, K, K), got {X.shape}")

    in_ch = int(X.shape[1])
    if expected_channels is not None and in_ch != expected_channels:
        raise ValueError(f"Expected {expected_channels} input channels, got {in_ch}")
    if expected_channels is None and in_ch not in (1, 3):
        raise ValueError(f"Expected 1 or 3 input channels, got {in_ch}")
    if X.shape[2] != X.shape[3]:
        raise ValueError(f"Transition matrices must be square, got {X.shape[2:]}")
    if X.shape[0] == 0:
        return

    matrix_channels = (
        int(n_matrix_channels)
        if n_matrix_channels is not None
        else (1 if in_ch == 1 else N_MATRIX_CHANNELS)
    )
    if not (1 <= matrix_channels <= in_ch):
        raise ValueError(f"Invalid n_matrix_channels={matrix_channels} for {in_ch} channels")

    for c in range(matrix_channels):
        validate_transition_matrices(X[:, c], atol=atol)

    for c in range(matrix_channels, in_ch):
        diff = np.asarray(X[:, c], dtype=np.float64)
        if not np.isfinite(diff).all() or diff.min() < -1 - atol or diff.max() > 1 + atol:
            raise ValueError("Derived difference channel must be finite and within [-1, 1]")
