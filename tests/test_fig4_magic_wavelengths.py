"""Inputs of Fig. 4: the tabulated magic wavelengths and the zeros of the calculated difference."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_fig4_magic_wavelengths as fig  # noqa: E402


def test_the_figure_reads_three_magic_wavelengths_with_their_intervals():
    magic = fig.magic_rows()
    assert [round(m[0]) for m in magic] == [1204, 1288, 1340]
    assert all(lo < lam < hi for lam, lo, hi in magic)


def test_each_tabulated_wavelength_is_a_zero_of_the_drawn_difference():
    grid, a5, a6 = fig.curves()
    diff = a6 - a5
    for lam, _, _ in fig.magic_rows():
        i = int(abs(grid - lam).argmin())
        assert diff[i - 3] * diff[i + 3] < 0, lam


def test_the_fourth_zero_lies_within_the_excluded_strip_of_a_resonance():
    """The search of the table excludes 1.5 nm on each side of a resonance, and the fourth zero lies 0.75 nm from one."""
    from rb5s6s import polarizability as P
    grid, a5, a6 = fig.curves()
    extra = fig.other_zeros(grid, a6 - a5, [m[0] for m in fig.magic_rows()])
    assert len(extra) == 1 and abs(extra[0] - 1297.53) < 0.02
    assert min(abs(extra[0] - p) for p in P._POLES_6S_NM) < 1.5
