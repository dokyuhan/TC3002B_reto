"""AST based Java and Python unit inspection shared by dataset building and live inference."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from tree_sitter import Language, Node, Parser
import tree_sitter_java

from src.preprocessing.parser import parse_tree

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


@dataclass(frozen=True)
class PythonUnitInspection:
    """Structural classification of a single Python code input."""

    is_single_top_level_function: bool
    has_empty_body: bool
    callable_count: int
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


def _python_function(node: Node) -> Node | None:
    """Return the `function_definition` behind a node (unwrapping decorators), if any."""
    if node.type == "function_definition":
        return node
    if node.type == "decorated_definition":
        inner = node.child_by_field_name("definition")
        if inner is not None and inner.type == "function_definition":
            return inner
    return None


def _is_python_stub_statement(node: Node) -> bool:
    """Return True for placeholder statements: `pass`, `...`, bare strings, or `NotImplementedError`."""
    if node.type == "pass_statement":
        return True
    if node.type == "expression_statement" and node.named_child_count == 1:
        return node.named_children[0].type in ("ellipsis", "string")
    if node.type == "raise_statement":
        return b"NotImplementedError" in (node.text or b"")
    return False


def _python_callable_has_statements(func_node: Node) -> bool:
    body = func_node.child_by_field_name("body")
    if body is None:
        return False
    statements = [n for n in body.named_children if n.type != "comment"]
    return bool(statements) and not all(_is_python_stub_statement(stmt) for stmt in statements)


def _iter_python_callables(root: Node) -> list[tuple[Node, Node]]:
    """Return `(outer_node, function_definition)` pairs in tree order."""
    callables: list[tuple[Node, Node]] = []
    stack: list[Node] = [root]
    while stack:
        node = stack.pop()
        if node.type == "decorated_definition":
            inner = node.child_by_field_name("definition")
            if inner is not None and inner.type == "function_definition":
                callables.append((node, inner))
                stack.extend(reversed(inner.named_children))
                continue
        elif node.type == "function_definition":
            callables.append((node, node))
        stack.extend(reversed(node.named_children))
    return callables


def inspect_python_single_unit(code: str) -> PythonUnitInspection:
    """Inspect a Python snippet via Tree Sitter for single function rules and stubs."""
    root = parse_tree(code, "python")
    top = [n for n in root.named_children if n.type != "comment"]
    is_single_top_level = len(top) == 1 and _python_function(top[0]) is not None

    callables = _iter_python_callables(root)
    non_empty = sum(1 for _, func in callables if _python_callable_has_statements(func))
    empty_body = len(callables) > 0 and non_empty == 0
    single_source = (
        callables[0][0].text.decode("utf-8", errors="replace")
        if len(callables) == 1 and callables[0][0].text is not None
        else None
    )

    return PythonUnitInspection(
        is_single_top_level_function=is_single_top_level,
        has_empty_body=empty_body,
        callable_count=len(callables),
        single_callable_source=single_source,
    )


def declares_top_level_type(code: str) -> bool:
    """Return True when the input declares a top level Java type or module."""
    return inspect_java_single_unit(code).declares_top_level_type


def is_single_function(code: str, language: str) -> bool:
    """Return True when the input follows the single bare function rule for `language`."""
    lang = language.strip().lower()
    if lang == "java":
        unit = inspect_java_single_unit(code)
        return not unit.declares_top_level_type and unit.callable_count == 1
    if lang == "python":
        return inspect_python_single_unit(code).is_single_top_level_function
    raise ValueError(f"Unsupported language for single function check: {language!r}")


def has_empty_body(code: str, language: str = "java") -> bool:
    """Return True when all declared callables contain only comments, docstrings, or stubs."""
    lang = language.strip().lower()
    if lang == "java":
        return inspect_java_single_unit(code).has_empty_body
    if lang == "python":
        return inspect_python_single_unit(code).has_empty_body
    raise ValueError(f"Unsupported language for empty body check: {language!r}")
