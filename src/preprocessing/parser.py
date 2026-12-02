"""Tree-sitter AST parsing: syntax-node types and state sequences."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from tree_sitter import Language, Node, Parser
import tree_sitter_java
import tree_sitter_python

from src.preprocessing.normalizer import normalize_source
from src.vocabulary import OTHER_STATE, SUPPORTED_LANGUAGES

COMMENT_NODES: frozenset[str] = frozenset(
    {
        "comment",
        "line_comment",
        "block_comment",
    }
)

SKIP_WRAPPER_NODES: frozenset[str] = frozenset(
    {
        # Root & body containers
        "program",
        "module",
        "translation_unit",
        "block",
        "compound_statement",
        "class_body",
        "interface_body",
        "enum_body",
        "constructor_body",
        "switch_block",
        "field_declaration_list",
        "declaration_list",
        "static_initializer",
        # Statement / expression / argument / parameter wrappers
        "expression_statement",
        "argument_list",
        "parenthesized_expression",
        "modifiers",
        "dimensions",
        "dimensions_expr",
        "formal_parameters",
        "parameters",
        "parameter_list",
        "condition_clause",
        "type_arguments",
        "type_parameters",
        "template_argument_list",
        "template_parameter_list",
        "subscript_argument_list",
        "access_specifier",
        "type_qualifier",
        "storage_class_specifier",
        "superclass",
        "super_interfaces",
        "type_list",
        "base_class_clause",
        "annotation",
        "marker_annotation",
        "decorator",
        "asterisk",
        "string_fragment",
        "string_content",
        "string_start",
        "string_end",
        "escape_sequence",
        "pattern_list",
        "expression_list",
        "as_pattern",
        "as_pattern_target",
        "type",
        "type_parameter",
        "dotted_name",
        "system_lib_string",
        "empty_statement",
        "labeled_statement",
    }
)

@dataclass(frozen=True)
class ParseResult:
    """Result of parsing source code into a 1D AST state sequence."""

    states: np.ndarray
    has_error: bool
    error_count: int
    token_count: int
    other_ratio: float


@dataclass(frozen=True)
class NodeTypes:
    """The syntax-node types of a program in tree order, before they become state ids."""

    types: list[str]
    has_error: bool
    error_count: int


@lru_cache(maxsize=4)
def _get_parser(language: str) -> Parser:
    """Build and cache a Tree-sitter 0.26+ Parser for a supported language."""
    if language == "java":
        return Parser(Language(tree_sitter_java.language()))
    if language == "python":
        return Parser(Language(tree_sitter_python.language()))
    raise ValueError(
        f"Unsupported language: {language!r}. Expected one of {sorted(SUPPORTED_LANGUAGES)}."
    )


def _is_docstring_statement(node: Node) -> bool:
    """True for a Python expression statement that is just a string (a docstring or a stray string)."""
    return (
        node.type == "expression_statement"
        and node.named_child_count == 1
        and node.named_children[0].type == "string"
    )


def parse_tree(source_code: str, language: str) -> Node:
    """Parse source code and return the root syntax node (no boilerplate stripping)."""
    lang = language.strip().lower()
    normalized = normalize_source(source_code, language=lang)
    return _get_parser(lang).parse(normalized.encode("utf-8")).root_node


def parse_to_node_types(
    source_code: str,
    language: str,
) -> NodeTypes:
    """Walk the AST and list the type of every node that counts (no comments, docstrings or wrappers)."""
    lang = language.strip().lower()
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Unsupported language: {language!r}. Expected one of {sorted(SUPPORTED_LANGUAGES)}."
        )

    normalized = normalize_source(source_code, language=lang)
    root = _get_parser(lang).parse(normalized.encode("utf-8")).root_node

    types: list[str] = []
    error_count = 0

    stack = [root]
    while stack:
        node = stack.pop()
        node_type = node.type

        if node_type == "ERROR" or node.is_missing:
            error_count += 1
            if node.children:
                stack.extend(reversed(node.children))
            continue

        if not node.is_named:
            continue

        if node_type in COMMENT_NODES:
            continue

        if lang == "python" and _is_docstring_statement(node):
            continue

        if node_type not in SKIP_WRAPPER_NODES:
            types.append(node_type)

        if node.children:
            stack.extend(reversed(node.children))

    return NodeTypes(types=types, has_error=bool(root.has_error or error_count > 0), error_count=error_count)


def node_types_to_states(node_types: Sequence[str], state_names: Sequence[str]) -> np.ndarray:
    """Map node types to state ids.

    `state_names` is a model's own list of states, whose last entry is "OTHER": each node type is the state
    with that name, and any type that is not in the list becomes OTHER.
    """
    lookup = {name: i for i, name in enumerate(state_names)}
    other_id = lookup[OTHER_STATE]
    return np.asarray([lookup.get(t, other_id) for t in node_types], dtype=np.int32)


def parse_to_state_sequence(
    source_code: str,
    language: str,
    state_names: Sequence[str],
) -> ParseResult:
    """Parse source code into a 1D int32 AST state ID sequence using the given state list."""
    parsed = parse_to_node_types(source_code, language)
    states = node_types_to_states(parsed.types, state_names)
    other_id = list(state_names).index(OTHER_STATE)
    token_count = int(states.size)
    other_ratio = float(np.mean(states == other_id)) if token_count > 0 else 0.0

    return ParseResult(
        states=states,
        has_error=parsed.has_error,
        error_count=parsed.error_count,
        token_count=token_count,
        other_ratio=other_ratio,
    )
