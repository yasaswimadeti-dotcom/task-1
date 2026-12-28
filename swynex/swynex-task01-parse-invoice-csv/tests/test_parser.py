"""Unit tests for parser.py covering explicit typing, errors, and CLI exit codes."""

from __future__ import annotations

import datetime
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from parser import (
    EXPECTED_COLUMNS,
    InvoiceRecord,
    main as cli_main,
    parse_invoice_csv,
    parse_row,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PRACTICE_CSV = PROJECT_ROOT / "input" / "original" / "practice-data.csv"
MOCK_JSON = PROJECT_ROOT / "input" / "original" / "mock-input.json"
SYNTHETIC_DIR = PROJECT_ROOT / "input" / "synthetic"


class TestInvoiceParser(unittest.TestCase):
    def test_t01_practice_data_explicit_types_and_mock_json_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_csv = tmp_path / "parsed.csv"
            out_json = tmp_path / "parsed.json"
            log_path = tmp_path / "run.log"

            result = parse_invoice_csv(
                input_path=PRACTICE_CSV,
                log_path=log_path,
                output_csv_path=out_csv,
                output_json_path=out_json,
            )

            self.assertIsNone(result.fatal_error)
            self.assertEqual(result.valid_count, 160)
            self.assertEqual(result.malformed_count, 0)
            self.assertEqual(result.total_data_rows, 160)

            first = result.records[0]
            self.assertIsInstance(first, InvoiceRecord)
            self.assertIsInstance(first.invoice_id, str)
            self.assertIsInstance(first.date, datetime.date)
            self.assertIsInstance(first.customer_code, str)
            self.assertIsInstance(first.quantity, int)
            self.assertIsInstance(first.unit_price, Decimal)
            self.assertIsInstance(first.tax_rate, Decimal)
            self.assertEqual(first.invoice_id, "INVOICE-0001")
            self.assertEqual(first.date, datetime.date(2026, 1, 1))
            self.assertEqual(first.quantity, 7)
            self.assertEqual(first.unit_price, Decimal("115"))
            self.assertEqual(first.tax_rate, Decimal("15"))

            parsed_json = json.loads(out_json.read_text(encoding="utf-8"))
            expected_json = json.loads(MOCK_JSON.read_text(encoding="utf-8"))
            self.assertEqual(parsed_json, expected_json)
            self.assertTrue(out_csv.is_file())
            self.assertTrue(log_path.is_file())

    def test_missing_file_returns_fatal_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "missing.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=tmp_path / "nonexistent.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNotNone(result.fatal_error)
            self.assertFalse(out_csv.exists())
            self.assertIn("not found", log_path.read_text(encoding="utf-8"))

    def test_empty_file_returns_fatal_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "empty.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=SYNTHETIC_DIR / "synthetic-empty.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNotNone(result.fatal_error)
            self.assertFalse(out_csv.exists())
            self.assertIn("missing header row", log_path.read_text(encoding="utf-8"))

    def test_header_only_writes_empty_output_with_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "header_only.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=SYNTHETIC_DIR / "synthetic-header-only.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNone(result.fatal_error)
            self.assertEqual(result.valid_count, 0)
            self.assertEqual(result.malformed_count, 0)
            self.assertEqual(
                out_csv.read_text(encoding="utf-8").strip(),
                ",".join(EXPECTED_COLUMNS),
            )
            self.assertIn("header only (0 data rows)", log_path.read_text(encoding="utf-8"))

    def test_bad_header_returns_fatal_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "bad_header.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=SYNTHETIC_DIR / "synthetic-bad-header.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNotNone(result.fatal_error)
            self.assertFalse(out_csv.exists())
            self.assertIn("Header mismatch", log_path.read_text(encoding="utf-8"))

    def test_missing_fields_never_silently_replaced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "missing_fields.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=SYNTHETIC_DIR / "synthetic-missing-fields.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNone(result.fatal_error)
            self.assertEqual(result.valid_count, 2)
            self.assertEqual(result.malformed_count, 6)
            log_text = log_path.read_text(encoding="utf-8")
            for field in EXPECTED_COLUMNS:
                self.assertIn(f"{field} is missing", log_text)

    def test_constraint_violations_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "constraints.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=SYNTHETIC_DIR / "synthetic-constraint-violations.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNone(result.fatal_error)
            self.assertEqual(result.valid_count, 2)
            self.assertEqual(result.malformed_count, 10)
            self.assertEqual(result.records[0].unit_price, Decimal("49.95"))
            self.assertEqual(result.records[0].tax_rate, Decimal("7.5"))

    def test_structural_malformations_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_path = tmp_path / "structural.log"
            out_csv = tmp_path / "out.csv"

            result = parse_invoice_csv(
                input_path=SYNTHETIC_DIR / "synthetic-structural-malformed.csv",
                log_path=log_path,
                output_csv_path=out_csv,
            )
            self.assertIsNone(result.fatal_error)
            self.assertEqual(result.valid_count, 2)
            self.assertEqual(result.malformed_count, 3)

    def test_row_edge_cases_dates_and_non_finite_decimals(self) -> None:
        seen: set[str] = set()
        cases = [
            # Compact ISO date must be rejected even though Python 3.12 fromisoformat accepts it.
            (["ID-1", "20260101", "C1", "1", "10", "5"], "YYYY-MM-DD"),
            # ISO week date must be rejected.
            (["ID-2", "2026-W01-1", "C1", "1", "10", "5"], "YYYY-MM-DD"),
            # Infinity and NaN must be rejected cleanly without raising InvalidOperation.
            (["ID-3", "2026-01-01", "C1", "1", "Inf", "5"], "finite number"),
            (["ID-4", "2026-01-01", "C1", "1", "0", "5"], "greater than 0"),
            (["ID-5", "2026-01-01", "C1", "1", "abc", "5"], "valid decimal"),
            (["ID-6", "2026-01-01", "C1", "1", "10", "NaN"], "finite number"),
            (["ID-7", "2026-01-01", "C1", "1", "10", "xyz"], "valid decimal"),
        ]
        for row, expected_fragment in cases:
            record, malformed = parse_row(row, line_number=2, seen_invoice_ids=seen)
            self.assertIsNone(record)
            self.assertIsNotNone(malformed)
            assert malformed is not None
            self.assertIn(expected_fragment, "; ".join(malformed.reasons))

        # A failed row must not reserve its invoice_id for subsequent valid rows.
        valid_rec, valid_err = parse_row(
            ["ID-1", "2026-01-01", "C1", "1", "10", "5"],
            line_number=3,
            seen_invoice_ids=seen,
        )
        self.assertIsNone(valid_err)
        self.assertIsNotNone(valid_rec)

        # Duplicate valid invoice_id must be rejected.
        dup_rec, dup_err = parse_row(
            ["ID-1", "2026-01-02", "C1", "1", "10", "5"],
            line_number=4,
            seen_invoice_ids=seen,
        )
        self.assertIsNone(dup_rec)
        self.assertIsNotNone(dup_err)
        assert dup_err is not None
        self.assertIn("duplicated", "; ".join(dup_err.reasons))

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # Clean input -> exit 0.
            self.assertEqual(
                cli_main(
                    [
                        "--input",
                        str(PRACTICE_CSV),
                        "--output-csv",
                        str(tmp_path / "ok.csv"),
                        "--log",
                        str(tmp_path / "ok.log"),
                        "--strict",
                    ]
                ),
                0,
            )
            # Malformed rows without --strict -> exit 0.
            self.assertEqual(
                cli_main(
                    [
                        "--input",
                        str(SYNTHETIC_DIR / "synthetic-constraint-violations.csv"),
                        "--output-csv",
                        str(tmp_path / "warn.csv"),
                        "--log",
                        str(tmp_path / "warn.log"),
                    ]
                ),
                0,
            )
            # Malformed rows with --strict -> exit 1.
            self.assertEqual(
                cli_main(
                    [
                        "--input",
                        str(SYNTHETIC_DIR / "synthetic-constraint-violations.csv"),
                        "--output-csv",
                        str(tmp_path / "strict.csv"),
                        "--log",
                        str(tmp_path / "strict.log"),
                        "--strict",
                    ]
                ),
                1,
            )
            # Fatal input error -> exit 2.
            self.assertEqual(
                cli_main(
                    [
                        "--input",
                        str(SYNTHETIC_DIR / "synthetic-empty.csv"),
                        "--output-csv",
                        str(tmp_path / "fatal.csv"),
                        "--log",
                        str(tmp_path / "fatal.log"),
                    ]
                ),
                2,
            )


if __name__ == "__main__":
    unittest.main()
