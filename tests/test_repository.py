"""The documents, figures and tables agree with each other."""

import json
import re
from pathlib import Path

import pytest

import rb5s6s
from rb5s6s.tables import read_table

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    ROOT / "README.md",
    ROOT / "START_HERE.md",
    ROOT / "CHANGELOG.md",
    ROOT / "analysis" / "README.md",
    *sorted((ROOT / "docs").glob("**/*.md")),
    *sorted((ROOT / "chapters").glob("**/*.md")),
]
EXAMPLES = [
    (page, i, code)
    for page in PAGES
    for i, code in enumerate(re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S))
]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_and_images_point_to_files(page):
    text = page.read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|href)="([^"]+)"', text)
    local = [t.split("#")[0] for t in targets if not t.startswith(("http", "mailto:", "#"))]
    missing = [t for t in local if t and not (page.parent / t).exists()]
    assert not missing


def anchors(page) -> set:
    """The anchors that GitHub gives to the headings of a page."""
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
    heads = [re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h) for h in re.findall(r"(?m)^#+ (.+)$", text)]
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("page", PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_to_sections_find_their_heading(page):
    found = re.findall(r"\]\(([^)\s]*)#([^)\s]+)\)", page.read_text(encoding="utf-8"))
    local = [(page.parent / name if name else page, anchor) for name, anchor in found if not name.startswith("http")]
    assert not [(target.name, anchor) for target, anchor in local if anchor not in anchors(target)]


def test_captions_hold_no_formulas():
    """GitHub shows a formula inside slanted text with its dollar signs."""
    lines = [(page.name, line) for page in PAGES for line in page.read_text(encoding="utf-8").splitlines()]
    assert not [(name, line[:60]) for name, line in lines if line.startswith("**Fig.") and "$" in line]


@pytest.mark.parametrize("page, i, code", EXAMPLES, ids=[f"{p.stem}-{i}" for p, i, _ in EXAMPLES])
def test_the_examples_of_the_pages_run(page, i, code, capsys):
    exec(compile(code, f"{page.name}, example {i}", "exec"), {})
    assert capsys.readouterr().out.strip()


def test_every_figure_has_its_script_and_is_shown():
    text = "".join(p.read_text(encoding="utf-8") for p in PAGES)
    for figure in (ROOT / "figures").glob("*.png"):
        assert figure.with_suffix(".py").exists(), figure.name
        assert f"figures/{figure.name}" in text, f"{figure.name} is not shown in any document"


def test_every_table_is_written_by_an_analysis_step():
    steps = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "analysis").glob("*.py"))
    for table in (ROOT / "results").glob("*.csv"):
        assert f'write_table("{table.stem}"' in steps, table.name


def test_the_version_is_the_same_everywhere():
    version = rb5s6s.__version__
    assert f'version = "{version}"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f"version: {version}" in (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert f"## {version}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"version {version}" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_the_readme_quotes_the_tables():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    line = next(
        r for r in read_table("line_fits") if (r["peak"], r["temperature_C"], r["power_mW"]) == (4192, 130, 225)
    )
    fit = next(r for r in read_table("self_broadening") if r["analysis"] == "with offset" and r["waist_um"] == 43)
    errors = {r["contribution"]: r["khz"] for r in read_table("self_broadening_errors")}
    theory = read_table("collision_theory")[0]
    atom = {r["quantity"]: r for r in read_table("polarizability")}
    difference = atom["alpha(6S) - alpha(5S) at 993 nm"]
    waist = read_table("waist_from_the_line")[0]
    for quote in (
        f"{line['total_mhz']:.2f} ± {line['total_err_mhz']:.2f} MHz",
        f"{line['collisional_mhz']:.2f} ± {line['collisional_err_mhz']:.2f} MHz",
        f"{fit['beta_khz']:.1f} ± {errors['total']:.1f} kHz",
        f"{theory['value']:.1f} ± {theory['error']:.1f} kHz",
        f"−{abs(difference['value']):.0f} ± {difference['error']:.0f}",
    ):
        assert quote in text, quote
    page = (ROOT / "docs" / "wiki" / "beam-waist-and-clipping.md").read_text(encoding="utf-8")
    assert f"{waist['waist_um']:.1f} ± {waist['waist_err_um']:.1f} µm" in page


def test_the_tutorial_runs(monkeypatch):
    import matplotlib

    matplotlib.use("Agg")
    monkeypatch.chdir(ROOT / "examples")
    notebook = json.loads((ROOT / "examples" / "tutorial.ipynb").read_text(encoding="utf-8"))
    names = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            exec("".join(cell["source"]), names)
    assert abs(names["fit"]["beta"] - 0.0035) > 3 * names["fit"].error(
        "beta"
    )  # the last fit has the wrong waist and no offset
