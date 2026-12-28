# Parse Invoice CSV — Task 01

A Python 3 script for the Swynex Technologies Python Developer Internship (Curriculum V2, Task 01). It reads invoice CSV files using explicit data types, skips malformed rows without filling in missing values, and logs every problem to a text file. All data in this repo is synthetic practice data with no real client info or credentials, and the code uses only the Python standard library.

## Workflow (Original to Output)

1. Read the input CSV (`input/original/practice-data.csv` or one of the test files in `input/synthetic/`) with `utf-8-sig` so optional BOMs and CRLF/LF line endings work cleanly.
2. Check that the file exists, is not empty, and has the exact header `invoice_id,date,customer_code,quantity,unit_price,tax_rate`.
3. Validate each row and convert fields into explicit Python types without replacing missing values with defaults. If a row fails one or more checks, collect every error on that row and keep going.
4. Write valid rows to `output/parsed-invoices.csv` (and optional JSON) and record warnings, malformed rows with raw data, and summary counts in `output/malformed-rows.log`.

## Fields & Assumptions

Based on [`input/original/data-dictionary.csv`](input/original/data-dictionary.csv) and [`input/original/practice-data.csv`](input/original/practice-data.csv) (160 rows, `INVOICE-0001` to `INVOICE-0160`, dates `2026-01-01` to `2026-05-30`, quantity 1–12, unit price 41–500, tax rate 0–18):

| Field | Example | Python Type | Unit / Format | Rule |
| --- | --- | --- | --- | --- |
| `invoice_id` | `INVOICE-0001` | `str` | Text ID | Required, non-empty, unique within the file |
| `date` | `2026-01-01` | `datetime.date` | ISO date | Required, strict `YYYY-MM-DD` and valid calendar date |
| `customer_code` | `Customer Code 1` | `str` | Customer code | Required, non-empty |
| `quantity` | `7` | `int` | Units | Required, whole number, `> 0` |
| `unit_price` | `115` | `decimal.Decimal` | Price per unit | Required, finite number, `> 0` |
| `tax_rate` | `15` | `decimal.Decimal` | Percent (`0`–`100`) | Required, finite number, `0 <= tax_rate <= 100` |

Assumptions:
- Missing or blank cells are always rejected and logged, never defaulted to `0` or today's date.
- `Decimal` is used for `unit_price` and `tax_rate` to avoid floating-point rounding issues. JSON export outputs whole numbers as integers so it matches `input/original/mock-input.json`.
- `date.fromisoformat()` in Python 3.12 accepts formats like `20260101`, so a regex check ensures only `YYYY-MM-DD` passes.
- `Decimal.is_finite()` runs before range checks so `NaN` and `Inf` get logged cleanly instead of crashing.
- A row's `invoice_id` is only marked as seen after the row passes all checks, so an earlier bad row does not block a later valid row with the same ID.
- Exit codes: `0` when parsing finishes (and no bad rows under `--strict`), `1` when malformed rows are found with `--strict`, and `2` for fatal file or header errors.

## Repository Layout & Changes

- `parser.py`: CLI and importable CSV parser (standard library only).
- `run_validation.py`: Runs the main parse and validation cases `T01`–`T05`, saving logs and outputs under `output/`.
- `tests/test_parser.py`: `unittest` suite with 10 tests covering types, errors, and CLI exit codes.
- `validation-template.csv`: Completed test record sheet (`T01`–`T05`) copied from the starter template, keeping the original columns and adding `T04` and `T05`.
- `input/original/`: Unmodified copies of the 4 starter files (`data-dictionary.csv`, `mock-input.json`, `practice-data.csv`, `validation-template.csv`).
- `input/synthetic/`: 6 synthetic test CSVs added because all 160 rows in `practice-data.csv` are valid and do not trigger error logging on their own.
- `output/`: Parsed outputs (`parsed-invoices.csv`, `parsed-invoices.json`), `malformed-rows.log`, and per-case files in `output/validation/`.

## How to Run

Requires Python 3.10+ (tested on Python 3.12) with no extra packages to install.

```bash
git clone https://github.com/yasaswimadeti-dotcom/task-1.git
cd task-1

# Parse practice-data.csv
python3 parser.py \
  --input input/original/practice-data.csv \
  --output-csv output/parsed-invoices.csv \
  --output-json output/parsed-invoices.json \
  --log output/malformed-rows.log \
  --strict

# Run validation cases (primary + T01-T05)
python3 run_validation.py

# Run unit tests
python3 -m unittest discover -s tests -v
```

## Validation Summary

Full expected/observed results and log excerpts are in [`validation-template.csv`](validation-template.csv) and `output/validation/`.

| Test | Case | Input | Result | Observed |
| --- | --- | --- | --- | --- |
| `T01` | Normal input | `practice-data.csv` | PASS | 160 valid, 0 malformed, exit `0`, JSON matches `mock-input.json` |
| `T02` | Missing or empty input | `synthetic-empty.csv`, `does-not-exist.csv`, `synthetic-missing-fields.csv` | PASS | Empty/missing exit `2`; missing fields: 2 valid, 6 logged, exit `1` (`--strict`) |
| `T03` | Constraint violation | `synthetic-constraint-violations.csv` | PASS | 2 valid (`49.95`, `7.5` kept), 10 logged violations, exit `1` (`--strict`) |
| `T04` | Structural errors | `synthetic-structural-malformed.csv` | PASS | 2 valid, 3 logged (4 cols, 7 cols, blank row), exit `1` (`--strict`) |
| `T05` | Header edge cases | `synthetic-header-only.csv`, `synthetic-bad-header.csv` | PASS | Header-only warns and exits `0`; bad header logs error and exits `2` |

All 10 unit tests in `tests/test_parser.py` pass (also checked in GitHub Actions on Python 3.10, 3.11, and 3.12).

## Limitations

- `data-dictionary.csv` does not specify a currency code, so formatted values like `$100` are rejected as non-numeric.
- Dates are validated as `YYYY-MM-DD` only; timestamps with time values (e.g., `2026-01-01T12:00:00Z`) are rejected.
- Duplicate `invoice_id` checks only apply within one CSV file, not across multiple files or a database.
- Valid records are held in memory before writing outputs, so very large files would need streaming writes instead.
- Columns must appear in the exact expected order, and derived columns (subtotals, tax amounts, grand totals) are not calculated.
