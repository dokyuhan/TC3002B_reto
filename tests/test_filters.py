"""Unit tests for AST based Java single unit inspection and fairness filters."""

from __future__ import annotations

from src.preprocessing.filters import (
    declares_top_level_type,
    has_empty_body,
    inspect_java_single_unit,
    inspect_python_single_unit,
    is_single_function,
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


def test_inspect_java_single_unit_extracts_single_callable_source_and_counts_multi_method() -> None:
    single_in_class = (
        "import java.util.*;\n"
        "public class Demo {\n"
        "    public int sum(int n) {\n"
        "        int s = 0;\n"
        "        for (int i = 0; i < n; i++) s += i;\n"
        "        return s;\n"
        "    }\n"
        "}\n"
    )
    insp = inspect_java_single_unit(single_in_class)
    assert insp.callable_count == 1
    assert insp.single_callable_source is not None
    assert insp.single_callable_source.startswith("public int sum(int n)")
    assert "class Demo" not in insp.single_callable_source
    assert "import java.util" not in insp.single_callable_source

    multi = (
        "public class TwoMethods {\n"
        "    public int a() { return 1; }\n"
        "    public int b() { return 2; }\n"
        "}\n"
    )
    multi_insp = inspect_java_single_unit(multi)
    assert multi_insp.callable_count == 2
    assert multi_insp.single_callable_source is None

    with_local_class = (
        "public void run() {\n"
        "    Runnable r = new Runnable() { public void run() { System.out.println(1); } };\n"
        "    r.run();\n"
        "}\n"
    )
    local_insp = inspect_java_single_unit(with_local_class)
    assert local_insp.callable_count == 2
    assert local_insp.single_callable_source is None


def test_inspect_python_single_unit_and_stub_checks() -> None:
    bare = "def add(a, b):\n    '''sum'''\n    return a + b\n"
    insp = inspect_python_single_unit(bare)
    assert insp.is_single_top_level_function is True
    assert insp.has_empty_body is False
    assert insp.callable_count == 1
    assert insp.single_callable_source is not None
    assert is_single_function(bare, "python") is True

    decorated = "@staticmethod\ndef greet():\n    return 'hi'\n"
    dec_insp = inspect_python_single_unit(decorated)
    assert dec_insp.is_single_top_level_function is True
    assert dec_insp.callable_count == 1
    assert dec_insp.single_callable_source is not None
    assert dec_insp.single_callable_source.startswith("@staticmethod")

    with_import = "import math\ndef f(x):\n    return math.sqrt(x)\n"
    assert is_single_function(with_import, "python") is False
    assert inspect_python_single_unit(with_import).callable_count == 1

    multi = "def a():\n    return 1\ndef b():\n    return 2\n"
    assert inspect_python_single_unit(multi).callable_count == 2
    assert inspect_python_single_unit(multi).single_callable_source is None

    assert has_empty_body("def f():\n    '''doc'''\n    pass\n", "python") is True
    assert has_empty_body("def f():\n    ...\n", "python") is True
    assert has_empty_body("def f():\n    raise NotImplementedError()\n", "python") is True
    assert has_empty_body("def f():\n    return 42\n", "python") is False
