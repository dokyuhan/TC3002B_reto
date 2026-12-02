"""Input rules shared by the training-data script and the app, so both treat code the same way.

The detector is trained on one bare function per sample (a Java method, or a Python `def`). These rules
decide what counts as that, and they are applied identically to human and AI code.
"""

from __future__ import annotations

import re

from tree_sitter import Node

from src.preprocessing.parser import parse_tree

# A Java sample that declares its own top-level type (the training data never kept these as they were).
_JAVA_TOP_LEVEL_TYPE = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s*)*(?:(?:public|private|protected|final|abstract|static)\s+)*"
    r"(?:class|interface|enum|record)\s"
)
_JAVA_COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)


def _java_has_empty_body(code: str) -> bool:
    """True when a Java method body contains nothing but whitespace and comments."""
    stripped = _JAVA_COMMENTS.sub("", code)
    start, end = stripped.find("{"), stripped.rfind("}")
    return start != -1 and end > start and not stripped[start + 1 : end].strip()


def _python_function(node: Node) -> Node | None:
    """Return the function_definition behind a top-level node (unwrapping decorators), if there is one."""
    if node.type == "function_definition":
        return node
    if node.type == "decorated_definition":
        inner = node.child_by_field_name("definition")
        if inner is not None and inner.type == "function_definition":
            return inner
    return None


def _python_top_level(code: str) -> list[Node]:
    """Top-level syntax nodes of Python code, without comments."""
    return [n for n in parse_tree(code, "python").named_children if n.type != "comment"]


def _is_python_stub_statement(node: Node) -> bool:
    """True for statements that do nothing: pass, `...`, a bare string, or raising NotImplementedError."""
    if node.type == "pass_statement":
        return True
    if node.type == "expression_statement" and node.named_child_count == 1:
        return node.named_children[0].type in ("ellipsis", "string")
    if node.type == "raise_statement":
        return b"NotImplementedError" in (node.text or b"")
    return False


def _python_has_empty_body(code: str) -> bool:
    """True when the first top-level Python function does nothing (only pass, `...`, docstring or comments)."""
    for node in _python_top_level(code):
        func = _python_function(node)
        if func is None:
            continue
        body = func.child_by_field_name("body")
        statements = [n for n in (body.named_children if body is not None else []) if n.type != "comment"]
        return all(_is_python_stub_statement(s) for s in statements)
    return False


def is_single_function(code: str, language: str) -> bool:
    """True when the code is exactly one bare function.

    Java: a method that does not declare its own class. Python: one `def` and nothing else
    (no imports, classes, extra functions or top-level statements).
    """
    if language == "java":
        return _JAVA_TOP_LEVEL_TYPE.match(code) is None
    top = _python_top_level(code)
    return len(top) == 1 and _python_function(top[0]) is not None


def has_empty_body(code: str, language: str) -> bool:
    """True when the function body has no statements, only comments, docstrings or placeholders (a stub)."""
    if language == "java":
        return _java_has_empty_body(code)
    return _python_has_empty_body(code)
