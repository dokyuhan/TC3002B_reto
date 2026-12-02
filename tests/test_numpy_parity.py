"""Verify numerical parity between PyTorch `AiCodeCNN`/`PlagiarismCNN` and `NumpyCnnClassifier`.

Requires PyTorch; skipped automatically when torch is not installed in the environment.
Run with: `uv run --group train pytest tests/test_numpy_parity.py`
"""

from __future__ import annotations

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from model_training.export_numpy import export_weights  # noqa: E402
from model_training.network.cnn_torch import AiCodeCNN, PlagiarismCNN  # noqa: E402
from src.models.cnn_numpy import NumpyCnnClassifier  # noqa: E402


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("in_channels", [1, 3])
def test_numpy_forward_matches_torch(tmp_path, seed: int, in_channels: int) -> None:
    """NumPy forward logits match PyTorch eval logits for 1 channel and 3 channel CNNs."""
    torch.manual_seed(seed)
    cls = AiCodeCNN if in_channels == 1 else PlagiarismCNN
    model = cls(in_channels=in_channels, n_states=12).eval()
    path = tmp_path / f"cnn_weights_{in_channels}ch.npz"
    export_weights(model.state_dict(), model.config, path)

    x = np.random.default_rng(seed).random((16, in_channels, 12, 12), dtype=np.float32)
    with torch.no_grad():
        expected = model(torch.from_numpy(x)).numpy()
    actual = NumpyCnnClassifier.load(path, expected_in_channels=in_channels).predict_logits(x)
    assert np.allclose(actual, expected, atol=1e-4)
