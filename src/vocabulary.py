"""Shared constants: supported languages, state-list size and the node type that marks a function."""

from __future__ import annotations

SUPPORTED_LANGUAGES: frozenset[str] = frozenset({"java", "python"})

# Every state is a syntax-node type of the language; the last state of each list is OTHER (all the rarer types).
OTHER_STATE: str = "OTHER"
# Number of states of the trained models: the 39 most frequent node types of the language plus OTHER.
MODEL_NUM_STATES: int = 40
# Negative sentinel keeps valid state IDs contiguous across 0..K-1 matrix indices.
PAD_TOKEN: int = -1

# The node type that marks "this code contains a function", by language (used by the app to reject non-functions).
FUNCTION_NODE_TYPES: dict[str, str] = {"java": "method_declaration", "python": "function_definition"}
