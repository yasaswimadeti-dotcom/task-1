"""Parse invoice CSV files with explicit type validation and malformed-row logging.

Swynex Technologies — Python Developer Internship (Curriculum V2 / Task 01).
Uses the Python 3 standard library only so the project runs with zero external installs.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import datetime
from decimal import Decimal, InvalidOperation
import json
import logging
from pathlib import Path
import re
import sys
import time
import uuid

EXPECTED_COLUMNS: tuple[str, ...] = (
    "invoice_id",
    "date",
    "customer_code",
    "quantity",
    "unit_price",
    "tax_rate",
)

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INT_RE = re.compile(r"^[+-]?\d+$")

DEFAULT_INPUT = Path("input/original/practice-data.csv")
DEFAULT_OUTPUT_CSV = Path("output/parsed-invoices.csv")
DEFAULT_LOG = Path("output/malformed-rows.log")


def _decimal_to_json_number(value: Decimal) -> int | float:
    """Serialize integral Decimals as JSON integers and fractional ones as floats."""
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _format_decimal_csv(value: Decimal) -> str:
    """Format Decimal cleanly without scientific notation."""
    normalized = format(value, "f")
    return normalized


@dataclass(frozen=True)
class InvoiceRecord:
    """Typed representation of a single valid invoice row."""

    invoice_id: str
    date: datetime.date
    customer_code: str
    quantity: int
    unit_price: Decimal
    tax_rate: Decimal

    def to_csv_row(self) -> list[str]:
        """Return fields ordered to match EXPECTED_COLUMNS for CSV output."""
        return [
            self.invoice_id,
            self.date.isoformat(),
            self.customer_code,
            str(self.quantity),
            _format_decimal_csv(self.unit_price),
            _format_decimal_csv(self.tax_rate),
        ]

    def to_json_dict(self) -> dict[str, str | int | float]:
        """Return a JSON-serializable dictionary matching mock-input.json types."""
        return {
            "invoice_id": self.invoice_id,
            "date": self.date.isoformat(),
            "customer_code": self.customer_code,
            "quantity": self.quantity,
            "unit_price": _decimal_to_json_number(self.unit_price),
            "tax_rate": _decimal_to_json_number(self.tax_rate),
        }


@dataclass(frozen=True)
class MalformedRow:
    """Audit record describing a row that failed parsing or constraint checks."""

    line_number: int
    invoice_id: str
    reasons: tuple[str, ...]
    raw_row: tuple[str, ...]


@dataclass(frozen=True)
class ParseResult:
    """Summary and artifacts returned from parsing an invoice CSV file."""

    input_path: Path
    records: list[InvoiceRecord]
    malformed_rows: list[MalformedRow]
    fatal_error: str | None = None

    @property
    def valid_count(self) -> int:
        return len(self.records)

    @property
    def malformed_count(self) -> int:
        return len(self.malformed_rows)

    @property
    def total_data_rows(self) -> int:
        return self.valid_count + self.malformed_count


def _parse_decimal(
    raw_value: str,
    field_name: str,
    errors: list[str],
) -> Decimal | None:
    """Parse a finite Decimal without replacing missing or invalid values."""
    if not raw_value:
        errors.append(f"{field_name} is missing")
        return None
    try:
        value = Decimal(raw_value)
    except InvalidOperation:
        errors.append(f"{field_name} must be a valid decimal number (got {raw_value!r})")
        return None
    if not value.is_finite():
        errors.append(f"{field_name} must be a finite number (got {raw_value!r})")
        return None
    return value


def parse_row(
    raw_row: list[str],
    line_number: int,
    seen_invoice_ids: set[str],
) -> tuple[InvoiceRecord | None, MalformedRow | None]:
    """Validate and convert a single CSV row into an InvoiceRecord or MalformedRow.

    Missing values are never silently replaced; every failing constraint is collected
    so the log records all issues on the row in one entry.
    """
    if not raw_row or all(cell.strip() == "" for cell in raw_row):
        return None, MalformedRow(
            line_number=line_number,
            invoice_id="<blank>",
            reasons=("Row is empty",),
            raw_row=tuple(raw_row),
        )

    if len(raw_row) != len(EXPECTED_COLUMNS):
        invoice_hint = raw_row[0].strip() if raw_row and raw_row[0].strip() else "<missing>"
        return None, MalformedRow(
            line_number=line_number,
            invoice_id=invoice_hint,
            reasons=(
                f"Expected {len(EXPECTED_COLUMNS)} columns, found {len(raw_row)}",
            ),
            raw_row=tuple(raw_row),
        )

    raw_invoice_id, raw_date, raw_customer, raw_qty, raw_price, raw_tax = (
        cell.strip() for cell in raw_row
    )
    errors: list[str] = []

    # 1. invoice_id: required non-empty text, unique within the file.
    invoice_id: str | None = None
    if not raw_invoice_id:
        errors.append("invoice_id is missing")
    else:
        if raw_invoice_id in seen_invoice_ids:
            errors.append(f"invoice_id is duplicated ({raw_invoice_id!r})")
        invoice_id = raw_invoice_id

    # 2. date: strict ISO-8601 calendar date (YYYY-MM-DD).
    parsed_date: datetime.date | None = None
    if not raw_date:
        errors.append("date is missing")
    elif not ISO_DATE_RE.match(raw_date):
        errors.append(f"date must match YYYY-MM-DD (got {raw_date!r})")
    else:
        try:
            parsed_date = datetime.date.fromisoformat(raw_date)
        except ValueError:
            errors.append(f"date is not a valid calendar date (got {raw_date!r})")

    # 3. customer_code: required non-empty text.
    customer_code: str | None = None
    if not raw_customer:
        errors.append("customer_code is missing")
    else:
        customer_code = raw_customer

    # 4. quantity: positive integer.
    quantity: int | None = None
    if not raw_qty:
        errors.append("quantity is missing")
    elif not INT_RE.match(raw_qty):
        errors.append(f"quantity must be an integer (got {raw_qty!r})")
    else:
        qty_value = int(raw_qty)
        if qty_value <= 0:
            errors.append(f"quantity must be greater than 0 (got {qty_value})")
        else:
            quantity = qty_value

    # 5. unit_price: finite Decimal strictly greater than 0.
    unit_price = _parse_decimal(raw_price, "unit_price", errors)
    if unit_price is not None and unit_price <= 0:
        errors.append(f"unit_price must be greater than 0 (got {raw_price!r})")
        unit_price = None

    # 6. tax_rate: finite Decimal percentage in [0, 100].
    tax_rate = _parse_decimal(raw_tax, "tax_rate", errors)
    if tax_rate is not None and not (Decimal("0") <= tax_rate <= Decimal("100")):
        errors.append(
            f"tax_rate must be between 0 and 100 inclusive (got {raw_tax!r})"
        )
        tax_rate = None

    if errors:
        return None, MalformedRow(
            line_number=line_number,
            invoice_id=raw_invoice_id if raw_invoice_id else "<missing>",
            reasons=tuple(errors),
            raw_row=tuple(raw_row),
        )

    assert invoice_id is not None
    assert parsed_date is not None
    assert customer_code is not None
    assert quantity is not None
    assert unit_price is not None
    assert tax_rate is not None

    seen_invoice_ids.add(invoice_id)
    return (
        InvoiceRecord(
            invoice_id=invoice_id,
            date=parsed_date,
            customer_code=customer_code,
            quantity=quantity,
            unit_price=unit_price,
            tax_rate=tax_rate,
        ),
        None,
    )


def _create_file_logger(log_path: Path) -> tuple[logging.Logger, logging.FileHandler]:
    """Create an isolated per-run logger writing UTC timestamps to log_path."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"invoice_parser.{uuid.uuid4().hex}")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    formatter = logging.Formatter(
        fmt="%(asctime)sZ | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    formatter.converter = time.gmtime
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger, handler


def _write_csv_output(output_csv_path: Path, records: list[InvoiceRecord]) -> None:
    """Write validated invoice records to a normalized UTF-8 CSV file."""
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    with output_csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(EXPECTED_COLUMNS)
        for record in records:
            writer.writerow(record.to_csv_row())


def _write_json_output(output_json_path: Path, records: list[InvoiceRecord]) -> None:
    """Write validated invoice records as formatted JSON with explicit types."""
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [record.to_json_dict() for record in records]
    with output_json_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def parse_invoice_csv(
    input_path: Path,
    log_path: Path,
    output_csv_path: Path | None = None,
    output_json_path: Path | None = None,
) -> ParseResult:
    """Parse an invoice CSV file, write valid outputs, and log malformed rows."""
    input_path = Path(input_path)
    log_path = Path(log_path)
    output_csv_path = Path(output_csv_path) if output_csv_path is not None else None
    output_json_path = Path(output_json_path) if output_json_path is not None else None

    logger, handler = _create_file_logger(log_path)
    records: list[InvoiceRecord] = []
    malformed_rows: list[MalformedRow] = []
    seen_invoice_ids: set[str] = set()

    try:
        logger.info("Starting parse for input=%s", input_path)

        if not input_path.is_file():
            error_msg = f"Input CSV file not found: {input_path}"
            logger.error(error_msg)
            return ParseResult(
                input_path=input_path,
                records=[],
                malformed_rows=[],
                fatal_error=error_msg,
            )

        with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader, None)

            if header is None:
                error_msg = "Input CSV file is empty: missing header row"
                logger.error(error_msg)
                return ParseResult(
                    input_path=input_path,
                    records=[],
                    malformed_rows=[],
                    fatal_error=error_msg,
                )

            normalized_header = [column.strip() for column in header]
            if normalized_header != list(EXPECTED_COLUMNS):
                error_msg = (
                    f"Header mismatch: expected {list(EXPECTED_COLUMNS)}, "
                    f"got {normalized_header}"
                )
                logger.error(error_msg)
                return ParseResult(
                    input_path=input_path,
                    records=[],
                    malformed_rows=[],
                    fatal_error=error_msg,
                )

            for line_number, raw_row in enumerate(reader, start=2):
                record, malformed = parse_row(raw_row, line_number, seen_invoice_ids)
                if malformed is not None:
                    malformed_rows.append(malformed)
                    logger.warning(
                        "MALFORMED | line=%d | invoice_id=%s | reasons=%s | raw=%r",
                        malformed.line_number,
                        malformed.invoice_id,
                        "; ".join(malformed.reasons),
                        list(malformed.raw_row),
                    )
                elif record is not None:
                    records.append(record)

        if not records and not malformed_rows:
            logger.warning("Input CSV contains header only (0 data rows)")

        if output_csv_path is not None:
            _write_csv_output(output_csv_path, records)
        if output_json_path is not None:
            _write_json_output(output_json_path, records)

        logger.info(
            "SUMMARY | total_rows=%d | valid_rows=%d | malformed_rows=%d | "
            "output_csv=%s | output_json=%s",
            len(records) + len(malformed_rows),
            len(records),
            len(malformed_rows),
            output_csv_path if output_csv_path is not None else "<none>",
            output_json_path if output_json_path is not None else "<none>",
        )
        return ParseResult(
            input_path=input_path,
            records=records,
            malformed_rows=malformed_rows,
        )
    except OSError as exc:
        error_msg = f"Failed to read input CSV file {input_path}: {exc}"
        logger.error(error_msg)
        return ParseResult(
            input_path=input_path,
            records=[],
            malformed_rows=[],
            fatal_error=error_msg,
        )
    finally:
        logger.removeHandler(handler)
        handler.close()


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    arg_parser = argparse.ArgumentParser(
        description="Parse an invoice CSV with explicit types and log malformed rows."
    )
    arg_parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Path to the input invoice CSV (default: input/original/practice-data.csv).",
    )
    arg_parser.add_argument(
        "--output-csv",
        type=Path,
        default=DEFAULT_OUTPUT_CSV,
        help="Path for the validated output CSV (default: output/parsed-invoices.csv).",
    )
    arg_parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path for the validated typed JSON output.",
    )
    arg_parser.add_argument(
        "--log",
        type=Path,
        default=DEFAULT_LOG,
        help="Path for the run and malformed-row log (default: output/malformed-rows.log).",
    )
    arg_parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 if any malformed data rows are detected.",
    )
    return arg_parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point.

    Exit codes:
        0: Parsing succeeded (and no malformed rows when --strict is set).
        1: Parsing succeeded but malformed rows were found with --strict.
        2: Fatal input error (missing file, empty file, unreadable file, bad header).
    """
    args = build_arg_parser().parse_args(argv)
    result = parse_invoice_csv(
        input_path=args.input,
        log_path=args.log,
        output_csv_path=args.output_csv,
        output_json_path=args.output_json,
    )

    if result.fatal_error is not None:
        print(f"ERROR: {result.fatal_error} (see log: {args.log})", file=sys.stderr)
        return 2

    print(
        f"Parsed {result.input_path}: "
        f"{result.valid_count} valid, {result.malformed_count} malformed "
        f"(total={result.total_data_rows}). Log: {args.log}"
    )
    if args.strict and result.malformed_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
