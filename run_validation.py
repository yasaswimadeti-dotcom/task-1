"""Run the primary invoice CSV parse and validation suite (T01-T05).

Generates the working outputs under output/ and validation logs under
output/validation/, asserting all expected counts, exit codes, and exact JSON
parity with input/original/mock-input.json.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

from parser import main as cli_main

PROJECT_ROOT = Path(__file__).resolve().parent
ORIGINAL_DIR = Path("input/original")
SYNTHETIC_DIR = Path("input/synthetic")
OUTPUT_DIR = Path("output")
VAL_DIR = OUTPUT_DIR / "validation"


def _run_cli(args: list[str], expected_exit: int, label: str) -> None:
    """Invoke parser CLI and verify the exit code matches expectations."""
    exit_code = cli_main(args)
    if exit_code != expected_exit:
        raise AssertionError(
            f"{label}: expected exit code {expected_exit}, got {exit_code}"
        )


def _load_json(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _count_csv_data_rows(path: Path) -> int:
    with path.open("r", encoding="utf-8") as handle:
        lines = [line for line in handle.read().splitlines() if line]
    return max(0, len(lines) - 1)


def _count_log_level(path: Path, marker: str) -> int:
    with path.open("r", encoding="utf-8") as handle:
        return sum(1 for line in handle if marker in line)


def main() -> int:
    os.chdir(PROJECT_ROOT)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VAL_DIR.mkdir(parents=True, exist_ok=True)

    practice_csv = ORIGINAL_DIR / "practice-data.csv"
    mock_json = ORIGINAL_DIR / "mock-input.json"

    # Primary deliverable run on the untouched original practice-data.csv.
    primary_csv = OUTPUT_DIR / "parsed-invoices.csv"
    primary_json = OUTPUT_DIR / "parsed-invoices.json"
    primary_log = OUTPUT_DIR / "malformed-rows.log"
    _run_cli(
        [
            "--input",
            str(practice_csv),
            "--output-csv",
            str(primary_csv),
            "--output-json",
            str(primary_json),
            "--log",
            str(primary_log),
            "--strict",
        ],
        expected_exit=0,
        label="PRIMARY",
    )
    assert _load_json(primary_json) == _load_json(mock_json), (
        "Primary JSON output does not match input/original/mock-input.json"
    )
    assert _count_csv_data_rows(primary_csv) == 160
    assert _count_log_level(primary_log, "| MALFORMED |") == 0

    # T01: Normal input.
    t01_csv = VAL_DIR / "t01-normal-parsed.csv"
    t01_json = VAL_DIR / "t01-normal-parsed.json"
    t01_log = VAL_DIR / "t01-normal.log"
    _run_cli(
        [
            "--input",
            str(practice_csv),
            "--output-csv",
            str(t01_csv),
            "--output-json",
            str(t01_json),
            "--log",
            str(t01_log),
            "--strict",
        ],
        expected_exit=0,
        label="T01",
    )
    assert _load_json(t01_json) == _load_json(mock_json)
    assert _count_csv_data_rows(t01_csv) == 160
    assert _count_log_level(t01_log, "| MALFORMED |") == 0

    # T02: Missing or empty input (empty file, missing file, missing required fields).
    t02_empty_csv = VAL_DIR / "t02-empty-parsed.csv"
    t02_empty_log = VAL_DIR / "t02-empty.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "synthetic-empty.csv"),
            "--output-csv",
            str(t02_empty_csv),
            "--log",
            str(t02_empty_log),
        ],
        expected_exit=2,
        label="T02-empty",
    )
    assert _count_log_level(t02_empty_log, "| ERROR |") == 1

    t02_missing_file_csv = VAL_DIR / "t02-missing-file-parsed.csv"
    t02_missing_file_log = VAL_DIR / "t02-missing-file.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "does-not-exist.csv"),
            "--output-csv",
            str(t02_missing_file_csv),
            "--log",
            str(t02_missing_file_log),
        ],
        expected_exit=2,
        label="T02-missing-file",
    )
    assert _count_log_level(t02_missing_file_log, "| ERROR |") == 1

    t02_missing_fields_csv = VAL_DIR / "t02-missing-fields-parsed.csv"
    t02_missing_fields_log = VAL_DIR / "t02-missing-fields.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "synthetic-missing-fields.csv"),
            "--output-csv",
            str(t02_missing_fields_csv),
            "--log",
            str(t02_missing_fields_log),
            "--strict",
        ],
        expected_exit=1,
        label="T02-missing-fields",
    )
    assert _count_csv_data_rows(t02_missing_fields_csv) == 2
    assert _count_log_level(t02_missing_fields_log, "| MALFORMED |") == 6

    # T03: Constraint violations (dates, qty, unit_price, tax_rate, duplicates).
    t03_csv = VAL_DIR / "t03-constraint-violations-parsed.csv"
    t03_log = VAL_DIR / "t03-constraint-violations.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "synthetic-constraint-violations.csv"),
            "--output-csv",
            str(t03_csv),
            "--log",
            str(t03_log),
            "--strict",
        ],
        expected_exit=1,
        label="T03",
    )
    assert _count_csv_data_rows(t03_csv) == 2
    assert _count_log_level(t03_log, "| MALFORMED |") == 10

    # T04: Structural row malformations (too few cols, too many cols, blank line).
    t04_csv = VAL_DIR / "t04-structural-malformed-parsed.csv"
    t04_log = VAL_DIR / "t04-structural-malformed.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "synthetic-structural-malformed.csv"),
            "--output-csv",
            str(t04_csv),
            "--log",
            str(t04_log),
            "--strict",
        ],
        expected_exit=1,
        label="T04",
    )
    assert _count_csv_data_rows(t04_csv) == 2
    assert _count_log_level(t04_log, "| MALFORMED |") == 3

    # T05: Header edge cases (header-only CSV and bad-header CSV).
    t05_header_only_csv = VAL_DIR / "t05-header-only-parsed.csv"
    t05_header_only_log = VAL_DIR / "t05-header-only.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "synthetic-header-only.csv"),
            "--output-csv",
            str(t05_header_only_csv),
            "--log",
            str(t05_header_only_log),
            "--strict",
        ],
        expected_exit=0,
        label="T05-header-only",
    )
    assert _count_csv_data_rows(t05_header_only_csv) == 0
    assert _count_log_level(t05_header_only_log, "header only (0 data rows)") == 1

    t05_bad_header_csv = VAL_DIR / "t05-bad-header-parsed.csv"
    t05_bad_header_log = VAL_DIR / "t05-bad-header.log"
    _run_cli(
        [
            "--input",
            str(SYNTHETIC_DIR / "synthetic-bad-header.csv"),
            "--output-csv",
            str(t05_bad_header_csv),
            "--log",
            str(t05_bad_header_log),
        ],
        expected_exit=2,
        label="T05-bad-header",
    )
    assert _count_log_level(t05_bad_header_log, "Header mismatch") == 1

    print("ALL VALIDATION CHECKS PASSED (PRIMARY + T01-T05).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
