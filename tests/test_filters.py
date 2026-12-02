"""Unit tests for AST based Java single unit inspection and fairness filters."""

from __future__ import annotations

from src.preprocessing.filters import (
    declares_top_level_type,
    has_empty_body,
    inspect_java_single_unit,
)


def test_inspect_java_single_unit_handles_imports_comments_and_modifiers() -> None:
    bare = inspect_java_single_unit("public int add(int a, int b) { return a + b; }")
    assert bare.declares_top_level_type is False
    assert bare.has_compilation_unit_header is False
    assert bare.should_wrap_in_class is True
    assert bare.has_empty_body is False
    assert bare.callable_count == 1

    with_import = inspect_java_single_unit(
        "import java.util.*;\npublic class Foo { public int f() { return 1; } }"
    )
    assert with_import.declares_top_level_type is True
    assert with_import.has_compilation_unit_header is True
    assert with_import.should_wrap_in_class is False
    assert with_import.has_empty_body is False

    comment_class = inspect_java_single_unit(
        "// header\npublic sealed class Bar { int f() { return 1; } }"
    )
    assert comment_class.declares_top_level_type is True
    assert comment_class.should_wrap_in_class is False

    import_bare = inspect_java_single_unit(
        "import java.util.List;\nint size(List<String> xs) { return xs.size(); }"
    )
    assert import_bare.declares_top_level_type is False
    assert import_bare.has_compilation_unit_header is True
    assert import_bare.should_wrap_in_class is False
    assert import_bare.callable_count == 1

    ann_type = inspect_java_single_unit("public @interface Marker {}")
    assert ann_type.declares_top_level_type is True
    assert declares_top_level_type("open module com.example {}") is True


def test_has_empty_body_ignores_strings_and_handles_annotations_and_multi_method_stubs() -> None:
    assert has_empty_body('public String url() { return "http://example.com"; }') is False
    assert (
        has_empty_body('public String a() { return "/*"; }\npublic String b() { return "*/"; }')
        is False
    )
    assert has_empty_body('@SuppressWarnings({"unchecked"})\npublic void stub() { /* TODO */ }') is True
    assert has_empty_body("public void noop() { ; }") is True
    assert has_empty_body("public class C { void a() {} void b() { /* stub */ } }") is True
    assert has_empty_body("public abstract void foo();") is True
    assert has_empty_body("public Foo(int x) { this.x = x; }") is False
    assert has_empty_body("public Foo(int x) { /* stub */ }") is True
