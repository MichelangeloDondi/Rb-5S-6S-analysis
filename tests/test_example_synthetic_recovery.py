"""The package's own self-validation example must keep working."""
from __future__ import annotations

import pathlib
import subprocess
import sys

import pytest

EX = pathlib.Path(__file__).resolve().parents[1] / "examples" / "synthetic_recovery.py"
ROOT = EX.parents[1]

pytestmark = pytest.mark.skipif(
    not EX.is_file(),
    reason=("examples/synthetic_recovery.py is not beside this test, which "
            "is the case in a built sdist. Run these from a git checkout."))


def test_the_example_runs_and_recovers(tmp_path):
    """Run it from a directory that is not the repository, with no env set."""
    env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT)}
    r = subprocess.run([sys.executable, str(EX)], cwd=tmp_path, env=env,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"example failed:\n{r.stdout}\n{r.stderr}"
    assert "VERDICT: PASS" in r.stdout, r.stdout
    assert "RECOVERY" in r.stdout and "ASSUMPTIONS" in r.stdout


def test_the_example_reads_no_dataset_and_no_private_tree():
    """The couplings that would make it a research script."""
    import ast
    src = EX.read_text()
    tree = ast.parse(src)
    body = tree.body[1:] if (tree.body and isinstance(tree.body[0], ast.Expr)
                             and isinstance(tree.body[0].value, ast.Constant)
                             ) else tree.body
    code = "\n".join(ast.unparse(n) for n in body)
    for forbidden in ("local/", "data_raw", "RB5S6S_SESSION", "results/",
                      "load_manifest", "trace_path", "open("):
        assert forbidden not in code, f"example reaches for {forbidden}"


def test_the_example_uses_the_line_built_atom_by_atom():
    """Generation and fit use the joint line, never the separable convolution, and no private helper."""
    src = EX.read_text()
    assert "joint_condition_profile" in src and 'model="joint"' in src
    assert "composite_profile" not in src and "convolution" not in src
    assert "_shared_profile_grid" not in src


def test_the_example_noise_law_is_the_bench_row():
    """The three coefficients the example draws its noise with are the committed row of the bench's noise law."""
    import ast
    import csv
    law = next(ast.literal_eval(n.value) for n in ast.parse(EX.read_text()).body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "LAW")
    row = next(r for r in csv.DictReader((ROOT / "results" / "noise_model.csv").open(encoding="utf-8"))
               if (r["role"], r["peak"], r["temperature_C"], r["power_mW"]) == ("p_sweep", "4192", "130", "225"))
    assert (law["a"], law["b"], law["c"]) == (float(row["a_V"]), float(row["b_V"]), float(row["c"]))
