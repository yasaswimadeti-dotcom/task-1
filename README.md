# Swynex Technologies — Python Developer Internship
## Curriculum V2 / Task 01: Parse Invoice CSV

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library%20Only-2ea44f)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

A zero-dependency Python 3 parser that reads invoice CSV files with **explicit type conversion**, enforces documented field constraints without silently replacing missing values, writes clean typed outputs (CSV and optional JSON), and records every malformed row or fatal input error in a structured UTF-8 log.

> **Disclaimer:** All inputs in this repository (`practice-data.csv`, `mock-input.json`, and `input/synthetic/*.csv`) are fictional, synthetic practice files created for a simulated internship exercise. No real client data, personal information, or credentials are included.

---

## Quick Start

```bash
git clone https://github.com/yasaswimadeti-dotcom/task-1.git
cd task-1
python3 run_validation.py
python3 -m unittest discover -s tests -v
```

---

## Original-to-Output Workflow

```text
input/original/practice-data.csv (160 untouched rows, CRLF)
input/synthetic/*.csv            (clearly labeled edge-case test files)
        │
        ▼
    parser.py
    ├── Validate file exists & CSV header matches EXPECTED_COLUMNS exactly
    ├── Read rows with utf-8-sig (handles optional BOM & CRLF/LF cleanly)
    ├── Parse & validate each field with explicit Python types (no silent defaults)
    ├── Collect all failing constraints per row (never stop on first bad row)
    └── Write artifacts:
        ├── Valid rows   ──► output/parsed-invoices.csv (normalized UTF-8 LF CSV)
        ├── Valid rows   ──► output/parsed-invoices.json (typed JSON, optional)
        └── Errors/audit ──► output/malformed-rows.log (UTC ISO timestamps + raw rows)
```

---

## Project Structure

```text
task-1/
├── .gitignore                          # Excludes bytecode, caches, and OS files
├── LICENSE                             # MIT License
├── README.md                           # Project documentation & evidence report
├── parser.py                           # CLI & library parser (Python stdlib only)
├── run_validation.py                   # Runs primary parse + validation suite T01-T05
├── validation-template.csv             # Completed test evidence sheet (T01-T05)
├── tests/
│   └── test_parser.py                  # Automated unittest suite (10 test cases)
├── input/
│   ├── original/                       # Unmodified starter files (byte-for-byte copies)
│   │   ├── data-dictionary.csv
│   │   ├── mock-input.json
│   │   ├── practice-data.csv
│   │   └── validation-template.csv
│   └── synthetic/                      # Clearly labeled synthetic edge-case inputs
│       ├── synthetic-empty.csv
│       ├── synthetic-header-only.csv
│       ├── synthetic-bad-header.csv
│       ├── synthetic-missing-fields.csv
│       ├── synthetic-constraint-violations.csv
│       └── synthetic-structural-malformed.csv
└── output/
    ├── parsed-invoices.csv             # 160 validated rows from practice-data.csv
    ├── parsed-invoices.json            # Typed JSON output matching mock-input.json
    ├── malformed-rows.log              # Audit log for primary run (0 malformed rows)
    └── validation/                     # Per-case outputs & logs for T01-T05
```

---

## Data Dictionary & Parsing Rules

Based on [`input/original/data-dictionary.csv`](input/original/data-dictionary.csv) and observed values in [`input/original/practice-data.csv`](input/original/practice-data.csv) (160 rows, `INVOICE-0001`–`INVOICE-0160`, dates `2026-01-01`–`2026-05-30`, `quantity` 1–12, `unit_price` 41–500, `tax_rate` 0–18):

| Field | Example | Python Type | Unit / Meaning | Enforced Constraint |
| --- | --- | --- | --- | --- |
| `invoice_id` | `INVOICE-0001` | `str` | Synthetic identifier; preserve as text | Required, non-empty after strip, unique within file |
| `date` | `2026-01-01` | `datetime.date` | ISO calendar date | Required, strict `YYYY-MM-DD` regex + valid calendar date |
| `customer_code` | `Customer Code 1` | `str` | Fictional customer code | Required, non-empty after strip |
| `quantity` | `7` | `int` | Item quantity (units) | Required, integer string (`^[+-]?\d+$`), strictly `> 0` |
| `unit_price` | `115` | `decimal.Decimal` | Unit price (fictional numeric currency unit) | Required, valid finite `Decimal`, strictly `> 0` |
| `tax_rate` | `15` | `decimal.Decimal` | Tax rate in percentage points (`0`–`100`) | Required, valid finite `Decimal`, `0 <= tax_rate <= 100` |

### Key Assumptions & Design Decisions
1. **No silent imputation:** Missing or blank fields are never defaulted to `0`, `""`, or today's date. Any missing field causes the row to be logged as `MALFORMED` and excluded from valid output.
2. **Exact financial types:** `unit_price` and `tax_rate` use `decimal.Decimal` internally to avoid binary floating-point rounding drift. JSON export serializes integral `Decimal` values as JSON integers and fractional ones as floats so the `practice-data.csv` output matches `input/original/mock-input.json` exactly.
3. **Strict ISO dates:** Python 3.12's `date.fromisoformat()` accepts compact strings like `20260101` and week dates like `2026-W01-1`; `parser.py` enforces `^\d{4}-\d{2}-\d{2}$` first so only standard `YYYY-MM-DD` dates pass.
4. **Non-finite guard:** `Decimal.is_finite()` is checked before numeric comparisons so values like `NaN` or `Inf` are logged cleanly instead of crashing with `InvalidOperation`.
5. **Duplicate ID handling:** An `invoice_id` is only added to `seen_invoice_ids` if its row passes all checks, so an earlier malformed row does not block a later valid row sharing that ID.
6. **Exit codes:**
   - `0` — Parsing completed (and no malformed rows if `--strict` is set).
   - `1` — Parsing completed, but malformed rows were found while `--strict` was passed.
   - `2` — Fatal input error (missing file, empty file without header, unreadable file, or header mismatch).

---

## Inputs vs. Synthetic Data & Changes Made

- **Original starter files (`input/original/`):** Preserved untouched (byte-for-byte copies of the provided files). Because `practice-data.csv` contains 160 clean records with 0 malformed rows, it alone cannot exercise error logging.
- **Synthetic test inputs (`input/synthetic/`):** Added 6 small, clearly labeled synthetic CSVs (zero real data) to test empty files, header-only files, bad headers, missing values across every column, constraint violations (including valid `Decimal` rows `49.95` and `7.5`), and structural row errors (wrong column counts and blank lines).
- **Changes made to starter template:** Copied `input/original/validation-template.csv` to the project root as `validation-template.csv`, preserved all original columns and rows `T01`–`T03`, populated expected/observed/evidence fields from actual runs, and added `T04` (structural row errors) and `T05` (header edge cases).

---

## Setup & Reproduction

- **Requirements:** Python 3.10+ (developed and tested on **Python 3.12.16**).
- **Dependencies:** **None** — standard library only (`argparse`, `csv`, `dataclasses`, `datetime`, `decimal`, `json`, `logging`, `pathlib`, `re`, `sys`, `time`, `unittest`, `uuid`).

### 1. Run the parser on `practice-data.csv`
```bash
python3 parser.py \
  --input input/original/practice-data.csv \
  --output-csv output/parsed-invoices.csv \
  --output-json output/parsed-invoices.json \
  --log output/malformed-rows.log \
  --strict
```

### 2. Run the full validation suite (primary + T01–T05)
```bash
python3 run_validation.py
```

### 3. Run the automated unit tests
```bash
python3 -m unittest discover -s tests -v
```

### 4. Example CLI call on a synthetic error dataset
```bash
python3 parser.py \
  --input input/synthetic/synthetic-constraint-violations.csv \
  --output-csv output/validation/t03-constraint-violations-parsed.csv \
  --log output/validation/t03-constraint-violations.log \
  --strict
# Exits with code 1; inspect output/validation/t03-constraint-violations.log
```

---

## Validation Summary

Full details and verbatim log excerpts are recorded in [`validation-template.csv`](validation-template.csv) and `output/validation/`.

| Test ID | Test Case | Input File(s) | Result | Key Observed Evidence |
| --- | --- | --- | --- | --- |
| `T01` | Normal input | `input/original/practice-data.csv` | **PASS** | `160` valid, `0` malformed, exit `0`, JSON matches `mock-input.json` exactly |
| `T02` | Missing or empty input | `synthetic-empty.csv`, `does-not-exist.csv`, `synthetic-missing-fields.csv` | **PASS** | Fatal `ERROR` (exit `2`) for empty/missing files; `2` valid & `6` logged missing-field rows (exit `1` w/ `--strict`) |
| `T03` | Constraint violation | `synthetic-constraint-violations.csv` | **PASS** | `2` valid (`Decimal` `49.95`, `7.5` preserved) & `10` logged violations (dates, qty, price, `NaN`, tax rate, duplicate ID) |
| `T04` | Structural row malformations | `synthetic-structural-malformed.csv` | **PASS** | `2` valid & `3` logged rows (4 cols, 7 cols, blank row) |
| `T05` | Header edge cases | `synthetic-header-only.csv`, `synthetic-bad-header.csv` | **PASS** | Header-only warns & exits `0`; bad header logs `ERROR` & exits `2` |

Automated unit tests (`tests/test_parser.py`): **10/10 passed**.

---

## Known Limitations

- **Currency unspecified:** `data-dictionary.csv` does not specify a currency code for `unit_price`, so prices are validated as positive finite `Decimal` values without currency conversion or formatting symbols (e.g., `$100` is rejected as non-numeric).
- **Date-only parsing:** Although `data-dictionary.csv` labels `date` as "ISO date/time", all supplied records use `YYYY-MM-DD`. Timestamps with time components (e.g., `2026-01-01T12:00:00Z`) are currently rejected until datetime requirements are specified.
- **In-file uniqueness only:** Duplicate `invoice_id` checks apply within a single CSV file; cross-file/database deduplication is out of scope.
- **Memory usage:** `parse_invoice_csv()` accumulates valid records in memory before writing JSON/CSV outputs; very large files (multi-GB) should stream rows to CSV instead.
- **Column order strictness:** Columns must match the exact expected order `invoice_id,date,customer_code,quantity,unit_price,tax_rate` (extra/reordered columns fail fast with exit code `2`).
- **No tax/total calculation:** Because the assignment focuses on typed CSV parsing and malformed-row logging, derived columns (line subtotal, tax amount, grand total) are intentionally not added.
