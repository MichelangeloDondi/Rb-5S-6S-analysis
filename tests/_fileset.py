"""Fileset."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _git(*args: str) -> list[str]:
    out = subprocess.run(["git", "-C", str(ROOT), *args],
                         capture_output=True, text=True)
    if out.returncode != 0:
        return []
    return [p for p in out.stdout.split("\n") if p]


def population(name: str, found, *, minimum: int = 1, unreachable=()):
    """Return a population, or REFUSE when it is emptier than it should be."""
    items = list(found)
    if len(items) < minimum:
        raise AssertionError(
            f"population {name!r} holds {len(items)} item(s), fewer than the "
            f"{minimum} it must have. An empty or shrunken population PASSES "
            "by grading nothing, which is the failure this refusal exists to "
            "prevent. Check that the query defining it still works: git "
            "returning nothing on error is the usual cause here.")
    if unreachable:
        raise AssertionError(
            f"population {name!r}: {len(unreachable)} item(s) were found but "
            f"could not be graded: {list(unreachable)[:5]}. A checker that "
            "counts what it parsed and stays quiet about what it could not is "
            "reporting a denominator it did not use.")
    return items


def tracked(*globs: str) -> list[str]:
    """Repo-relative paths git already tracks, matching `globs`."""
    return _git("ls-files", *globs)


def about_to_be_tracked(*globs: str) -> list[str]:
    """Repo-relative paths git would add on the next `git add -A`."""
    return _git("ls-files", "--others", "--exclude-standard", *globs)


def tracked_and_new(*globs: str) -> list[str]:
    """Tracked and new."""
    return sorted(set(tracked(*globs)) | set(about_to_be_tracked(*globs)))


def existing(paths: list[str]) -> list[str]:
    """Drop entries with no file on disk, which is what a staged deletion looks like between `git
    rm --cached` and the write.
    """
    return [p for p in paths if (ROOT / p).exists()]


def listed(rels, root: Path = ROOT) -> list[str]:
    """The files of `rels`, each required to exist: a page deleted by mistake fails the test that lists it."""
    missing = [rel for rel in rels if not (Path(root) / rel).exists()]
    assert not missing, f"listed files missing from this copy: {missing}"
    return list(rels)


def left_out(rel: str, root: Path = ROOT) -> bool:
    """True when `rel` is not part of this checkout."""
    return not (Path(root) / rel).exists()


def skip_if_left_out(rel: str, root: Path = ROOT) -> None:
    """Skip the calling test when `rel` is not part of this checkout."""
    if left_out(rel, root):
        import pytest
        pytest.skip(f"{rel} is not part of this checkout")
