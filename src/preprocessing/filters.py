"""AST based Java unit inspection shared by dataset building and live inference."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from tree_sitter import Language, Node, Parser
import tree_sitter_java

TOP_LEVEL_TYPE_NODES: frozenset[str] = frozenset(
    {
        "class_declaration",
        "interface_declaration",
        "enum_declaration",
        "record_declaration",
        "annotation_type_declaration",
        "module_declaration",
    }
)

COMPILATION_UNIT_HEADER_NODES: frozenset[str] = frozenset(
    {
        "package_declaration",
        "import_declaration",
    }
)

CALLABLE_NODES: frozenset[str] = frozenset(
    {
        "method_declaration",
        "constructor_declaration",
        "compact_constructor_declaration",
    }
)

COMMENT_NODES: frozenset[str] = frozenset({"line_comment", "block_comment"})


@dataclass(frozen=True)
class JavaUnitInspection:
    """Structural classification of a single Java code input."""

    declares_top_level_type: bool
    has_compilation_unit_header: bool
    has_empty_body: bool
    callable_count: int
    should_wrap_in_class: bool
    single_callable_source: str | None = None


@lru_cache(maxsize=1)
def _java_parser() -> Parser:
    return Parser(Language(tree_sitter_java.language()))


def _callable_has_statements(node: Node) -> bool:
    body = node.child_by_field_name("body")
    if body is None:
        return False
    return any(child.type not in COMMENT_NODES for child in body.named_children)


def _iter_callables(root: Node) -> list[Node]:
    callables: list[Node] = []
    stack: list[Node] = [root]
    while stack:
        node = stack.pop()
        if node.type in CALLABLE_NODES:
            callables.append(node)
        stack.extend(reversed(node.named_children))
    return callables


def inspect_java_single_unit(code: str) -> JavaUnitInspection:
    """Inspect a Java snippet via Tree Sitter without regex fragility."""
    parser = _java_parser()
    raw_tree = parser.parse(code.encode("utf-8", errors="replace"))

    has_top_level_type = False
    has_header = False
    for child in raw_tree.root_node.named_children:
        if child.type in COMMENT_NODES:
            continue
        if child.type in TOP_LEVEL_TYPE_NODES:
            has_top_level_type = True
        elif child.type in COMPILATION_UNIT_HEADER_NODES:
            has_header = True

    should_wrap = not (has_top_level_type or has_header)
    if should_wrap:
        wrapped = f"class W {{\n{code}\n}}"
        callable_tree = parser.parse(wrapped.encode("utf-8", errors="replace"))
    else:
        callable_tree = raw_tree

    callables = _iter_callables(callable_tree.root_node)
    non_empty = sum(1 for node in callables if _callable_has_statements(node))
    empty_body = len(callables) > 0 and non_empty == 0
    single_source = (
        callables[0].text.decode("utf-8", errors="replace")
        if len(callables) == 1 and callables[0].text is not None
        else None
    )

    return JavaUnitInspection(
        declares_top_level_type=has_top_level_type,
        has_compilation_unit_header=has_header,
        has_empty_body=empty_body,
        callable_count=len(callables),
        should_wrap_in_class=should_wrap,
        single_callable_source=single_source,
    )


def declares_top_level_type(code: str) -> bool:
    """Return True when the input declares a top level Java type or module."""
    return inspect_java_single_unit(code).declares_top_level_type


def has_empty_body(code: str) -> bool:
    """Return True when all declared Java callables contain no executable statements."""
    return inspect_java_single_unit(code).has_empty_body
