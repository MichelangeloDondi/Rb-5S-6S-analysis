"""Tests that the self-validation example of the package runs."""
from __future__ import annotations

import pathlib
import subprocess
import sys


EX = pathlib.Path(__file__).resolve().parents[1] / "examples" / "synthetic_recovery.py"
ROOT = EX.parents[1]



def test_the_example_runs_and_recovers(tmp_path):
    """Run the example from a directory outside the repository, with no environment set."""
    env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT)}
    r = subprocess.run([sys.executable, str(EX)], cwd=tmp_path, env=env,
                       capture_output=True, text=True)
    assert r.returncode == 0, f"example failed:\n{r.stdout}\n{r.stderr}"
    assert "Result: PASS" in r.stdout, r.stdout
    assert "Recovery of the injected widths" in r.stdout and "Settings of the simulation" in r.stdout


def test_the_example_reads_no_dataset_and_no_private_tree():
    """The example does not reach for private data, results files or environment variables."""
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
    """Generation and fit use the joint line only, with no helper."""
    src = EX.read_text()
    assert "joint_condition_profile" in src and 'model="joint"' in src
    assert "composite_profile" not in src and "separable" not in src
    assert "_shared_profile_grid" not in src


def test_the_example_noise_law_is_the_bench_row():
    """The three noise coefficients of the example equal the committed row of the noise law."""
    import ast
    import csv
    law = next(ast.literal_eval(n.value) for n in ast.parse(EX.read_text()).body
               if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "LAW")
    row = next(r for r in csv.DictReader((ROOT / "results" / "noise_model.csv").open(encoding="utf-8"))
               if (r["role"], r["peak"], r["temperature_C"], r["power_mW"]) == ("p_sweep", "4192", "130", "225"))
    assert (law["a"], law["b"], law["c"]) == (float(row["a_V"]), float(row["b_V"]), float(row["c"]))
