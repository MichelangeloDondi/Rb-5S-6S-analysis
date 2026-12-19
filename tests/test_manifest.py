"""Integrity tests of the 2025 dataset: the acquisition log and, where the raw traces are present, their checksums."""

import csv
import hashlib
from collections import Counter

import pytest

from rb5s6s.config import DATA_RAW_DIR, MANIFEST_CSV
from conftest import requires_raw_traces

EXPECTED_COUNTS = {
    ("p_sweep", "canonical"): 100,       # 4 peaks x 5 powers x 5 repeats
    ("p_sweep", "discarded"): 1,         # trace discarded during the curation of 2025 (4207, 25 mW)
    ("t_sweep", "canonical"): 59,        # 4 lines x {70, 90, 110 C} x 5 repeats, less one duplicate save of 4154 at 70 C
    ("t_sweep", "discarded"): 3,         # traces discarded during the curation of 2025
    ("ruler_t", "canonical"): 61,        # calibration blocks of the temperature series
    ("ruler_p", "canonical"): 44,        # calibration blocks before and after each power series
    ("excluded", "excluded"): 29,        # interrupted first power series of 4154 with its calibration traces
}
EXPECTED_TOTAL = 297


@pytest.fixture(scope="module")
def rows():
    with open(MANIFEST_CSV, newline="") as f:
        return list(csv.DictReader(f))


def test_total_row_count(rows):
    assert len(rows) == EXPECTED_TOTAL


def test_paths_and_hashes_unique(rows):
    paths = [r["file"] for r in rows]
    hashes = [r["md5"] for r in rows]
    assert len(set(paths)) == len(paths), "duplicate file path in manifest"
    assert len(set(hashes)) == len(hashes), "two files have the same MD5 checksum"


@requires_raw_traces
def test_every_file_present_and_bitexact(rows):
    # Re-hash the whole dataset (about 16 MB) to confirm that the frozen data have not been
    # modified.
    bad = []
    for r in rows:
        p = DATA_RAW_DIR / r["file"]
        if not p.is_file():
            bad.append(f"missing: {r['file']}")
        elif hashlib.md5(p.read_bytes()).hexdigest() != r["md5"]:
            bad.append(f"hash mismatch: {r['file']}")
    assert not bad, bad


def test_counts_of_role_and_flag(rows):
    counts = Counter((r["role"], r["flag"]) for r in rows)
    assert dict(counts) == EXPECTED_COUNTS


def test_t130_identity(rows):
    # The 130 C point of the temperature sweep is the 225 mW point of the power sweep: exactly
    # 20 rows (4 peaks x 5 repeats), each sharing its hash with a '130c' file name in the
    # original data directory.
    t130 = [r for r in rows if r["serves_t130"] == "True"]
    assert len(t130) == 20
    assert all(r["role"] == "p_sweep" and r["power_mW"] == "225" for r in t130)
    assert all("130c" in r["source_paths"] for r in t130)


def test_known_duplicate_files_keep_both_source_names(rows):
    # Pairs of files with identical bytes and two names in the original curated directories.
    # Their merged manifest rows keep both source names, which prevents counting the same
    # acquisition twice as a repeat.
    def sources_of(file_end):
        for r in rows:
            if r["file"].endswith(file_end):
                return r["source_paths"]
        raise AssertionError(f"row not found: {file_end}")

    s = sources_of("t_sweep/4154nm_T70C_P225mWi_RFoff_r1.csv")
    assert "temperature/4154nm_070c1.csv" in s and "temperature/4154nm_070c2.csv" in s

    s = sources_of("rulers_t/4192nm_T90C_P225mWi_RFon_r3.csv")
    assert "4192nm_eom_090c3.csv" in s and "4192nm_eom_090c4.csv" in s

    s = sources_of("rulers_p/4192nm_T130C_Punknown_RFon_after_r3.csv")
    assert "4192nm_eom_after3.csv" in s and "4192nm_eom_after4.csv" in s


def test_canonical_grid_completeness(rows):
    # Every canonical condition has 5 unique repeats, except 4154@70C, which has 4 (a
    # documented double save; a fifth distinct acquisition exists with flag=extra_uncurated
    # pending quality control).
    t = Counter((r["peak"], r["temperature_C"]) for r in rows
                if r["role"] == "t_sweep" and r["flag"] == "canonical")
    for (peak, temp), n in t.items():
        expected = 4 if (peak, temp) == ("4154", "70") else 5
        assert n == expected, f"t_sweep {peak}@{temp}C: {n} repeats"
    p = Counter((r["peak"], r["power_mW"]) for r in rows
                if r["role"] == "p_sweep" and r["flag"] == "canonical")
    assert all(n == 5 for n in p.values())
    assert len(p) == 20  # 4 peaks x 5 powers


def test_flags_match_folders(rows):
    # The folder structure mirrors the flag: rejected data are not stored inside the canonical
    # role folders, where a loop over files could pick them up.
    role_dirs = {"t_sweep": "t_sweep", "p_sweep": "p_sweep",
                 "ruler_t": "rulers_t", "ruler_p": "rulers_p",
                 # "review" is a classification token of the manifest
                 "excluded": "excluded", "review": "review"}
    for r in rows:
        top = r["file"].split("/")[0]
        if r["flag"] == "excluded":
            assert top == "excluded", r["file"]
        elif r["flag"] == "discarded":
            assert top == "discarded", r["file"]
        else:
            assert top == role_dirs[r["role"]], r["file"]


def test_nothing_needs_review(rows):
    # "review" is a classification token of the manifest
    assert not [r for r in rows if r["flag"] == "review"]
