"""Tests of the autouse fixture that restores `stark.COMPANIONS` (one passing, one failing case)."""
from __future__ import annotations

from pathlib import Path

import pytest

from rb5s6s import stark

ROOT = Path(__file__).resolve().parents[1]


def test_a_test_may_switch_the_companion_on():
    """Stands in for any test that loads a script which sets the layer."""
    assert stark.COMPANIONS is None, (
        "the companion was already on when this test started, so the fixture "
        "did not restore it after an earlier test")
    stark.COMPANIONS = {"ratio": 1.2511, "scale": 1.0, "cycles": 1.0}
    assert stark.companion_gamma_mhz(5.8, "4192") > 1.0, \
        "the layer should be live once the global is set"


def test_the_next_test_gets_it_back_off():
    """The restoration, as seen from a test that would otherwise start with the layer set."""
    assert stark.COMPANIONS is None, (
        "stark.COMPANIONS leaked from the previous test; the conftest fixture "
        "is not restoring it")
    assert stark.companion_gamma_mhz(5.8, "4192") == 0.0, \
        "with the global unset the companion must contribute nothing"


def _module_scope_script_imports(source: str) -> list[str]:
    """Imports of anything under scripts/ at module scope of a test file."""
    import ast
    tree = ast.parse(source)
    hits = []

    def _walk(node):
        for child in ast.iter_child_nodes(node):
            # a function or class body does not run at import
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef,
                                  ast.ClassDef)):
                continue
            if isinstance(child, ast.Import):
                hits.extend(a.name for a in child.names
                            if a.name.split(".")[0] == "scripts")
            elif isinstance(child, ast.ImportFrom):
                if (child.module or "").split(".")[0] == "scripts":
                    hits.append(child.module)
            elif isinstance(child, ast.Call):
                fn = child.func
                name = (fn.attr if isinstance(fn, ast.Attribute) else
                        fn.id if isinstance(fn, ast.Name) else "")
                if name in ("import_module", "__import__") and child.args:
                    arg = child.args[0]
                    if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                            and arg.value.split(".")[0] == "scripts"):
                        hits.append(arg.value)
            _walk(child)

    _walk(tree)
    return hits


def test_no_test_imports_a_script_at_module_scope():
    """No test file imports a script at module scope, since that would run it during collection."""
    offenders = {}
    for path in sorted((ROOT / "tests").glob("*.py")):
        hits = _module_scope_script_imports(path.read_text(encoding="utf-8"))
        if hits:
            offenders[path.name] = hits
    assert not offenders, (
        "these import a script at module scope, which runs it during pytest "
        f"collection, so the conftest fixture cannot help: {offenders}. Load it "
        "inside the test body with importlib instead.")


@pytest.mark.parametrize("src,fires", [
    ("from scripts.run_linefit import main\n", True),
    ("import scripts.run_kernel_mc as k\n", True),
    ("import scripts\n", True),
    ("try:\n    import scripts.run_x\nexcept ImportError:\n    pass\n", True),
    ("if True:\n    import scripts.run_x\n", True),
    ("import importlib\nk = importlib.import_module('scripts.run_x')\n", True),
    ("__import__('scripts.run_x')\n", True),
    ("import contextlib\nwith contextlib.suppress(Exception):\n    import scripts.run_x\n", True),
    # the idiom that the tests use: the import inside the test body
    ("def test_x():\n    from scripts.run_x import y\n    assert y\n", False),
    ("class C:\n    import scripts.run_x\n", False),
    ("def go():\n    return __import__('scripts.run_x')\n", False),
    ("import importlib.util\nspec = importlib.util.spec_from_file_location('m', P)\n", False),
    ("from rb5s6s import stark\n", False),
])
def test_the_module_scope_guard_fires_on_the_shape_it_names(src, fires):
    """The scanner flags module-scope imports and accepts the import inside a test body."""
    assert bool(_module_scope_script_imports(src)) is fires, src


def _run_two_modules(tmp_path, with_module_restore: bool):
    """Run two modules in a fresh pytest process.

    The first switches the layer on inside a module-scoped fixture, and the module collected
    after it asserts that the layer is off.
    """
    import subprocess
    import sys
    import textwrap
    tmp_path.mkdir(parents=True, exist_ok=True)
    real = ROOT / "tests" / "conftest.py"
    names = ["_restore_stark_companions"] + (
        ["_restore_stark_companions_per_module"] if with_module_restore else [])
    (tmp_path / "conftest.py").write_text(textwrap.dedent(f"""
        import importlib.util
        _spec = importlib.util.spec_from_file_location("real_conftest", {str(real)!r})
        _m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
        """) + "".join(f"{n} = _m.{n}\n" for n in names))
    (tmp_path / "test_a_pollutes.py").write_text(textwrap.dedent("""
        import pytest
        from rb5s6s import stark

        @pytest.fixture(scope="module")
        def loader():
            stark.COMPANIONS = {"ratio": 1.2511, "scale": 1.0}
            return True

        def test_uses_the_loader(loader):
            assert stark.COMPANIONS is not None
        """))
    (tmp_path / "test_b_reads.py").write_text(textwrap.dedent("""
        from rb5s6s import stark

        def test_the_layer_is_off_in_the_next_module():
            assert stark.COMPANIONS is None
        """))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        "--rootdir", str(tmp_path), "test_a_pollutes.py", "test_b_reads.py"],
                       cwd=tmp_path, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_a_module_scoped_loader_is_undone_at_module_teardown(tmp_path):
    """With the module-scoped restore the next module sees it off."""
    rc, out = _run_two_modules(tmp_path / "with", True)
    assert rc == 0, out


def test_the_per_test_restore_alone_cannot_undo_a_module_scoped_loader(tmp_path):
    """With only the per-test fixture the same two modules fail in the second module.

    The module-scoped fixture prevents exactly this failure.
    """
    rc, out = _run_two_modules(tmp_path / "without", False)
    assert rc != 0 and "test_the_layer_is_off_in_the_next_module" in out, out
