# LinkedIn Post Draft — Swynex Task 01 (Parse Invoice CSV)

Copy, review, replace `[YOUR_GITHUB_REPO_URL]` with the link to your public GitHub repository, and personalize any wording before publishing.

---

## Draft Post

Just wrapped up **Task 01: Parse Invoice CSV** as part of the **Swynex Technologies Python Developer Internship**!

For this simulated invoice-processing task, I built a zero-dependency Python 3 CSV parser that validates every record using explicit types instead of silently replacing missing or bad data.

**What I built:**
- **Explicit type parsing:** `invoice_id` and `customer_code` preserved as `str`, strict ISO `YYYY-MM-DD` dates (`datetime.date`), positive integer quantities (`int`), and exact `decimal.Decimal` values for `unit_price` and `tax_rate` (percentage `0–100`).
- **Structured malformed-row logging:** Captures UTC timestamps, line number, invoice ID hint, every failing constraint on the row, and raw CSV values without stopping on the first bad row.
- **Clean exit codes & outputs:** Produces normalized UTF-8 CSV + optional typed JSON (verified for exact parity with the provided `mock-input.json`) and supports `--strict` mode (`0` clean, `1` malformed rows, `2` fatal input/header error).
- **Validation & automated tests:** Since all 160 rows in `practice-data.csv` were valid, I created 6 clearly labeled synthetic edge-case CSVs covering empty/missing files, missing fields, invalid dates, non-finite numbers (`NaN`/`Inf`), out-of-range tax rates, duplicate IDs, wrong column counts, and bad headers—documented in `validation-template.csv` (`T01`–`T05`, all passing) and backed by a 10-test `unittest` suite.

**Key takeaway:** Using `Decimal` with `is_finite()` checks and enforcing `YYYY-MM-DD` before `date.fromisoformat()` avoids subtle Python parsing bugs while keeping the audit trail complete and reproducible using only the Python standard library.

Explore the full code, synthetic datasets, validation evidence, and README on GitHub:
[YOUR_GITHUB_REPO_URL]

#Python #SoftwareEngineering #DataValidation #CleanCode #SwynexTechnologies #Internship #LearningByBuilding

---

## How to Submit on the Portal

1. **Review the project folder** (`swynex-task01-parse-invoice-csv/`) so you understand how `parser.py`, `run_validation.py`, and `validation-template.csv` work and can answer reviewer questions.
2. **Optional quick local check:** Run these inside the folder (requires Python 3.10+, no `pip install`):
   - `python3 run_validation.py`
   - `python3 -m unittest discover -s tests -v`
3. **Create a public GitHub repository** (e.g., `swynex-task01-parse-invoice-csv`) and push the entire folder contents.
4. **Publish your LinkedIn post** using the draft above with your real GitHub repo link (or upload a short explanation doc to Google Drive if you don't use LinkedIn).
5. **Submit on the Swynex portal:**
   - **Project link:** your public GitHub repo URL
   - **Project explanation:** your public LinkedIn post link (or Google Drive doc link)
6. **Before clicking Submit:** Double-check the portal's *Submission Checklist* PDF to make sure no extra file or naming rule was added.
