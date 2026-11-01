# APL CRM — Supplier PO TXT formatting and quote restore (2026-11-01)

## What is delivered

- The previous quote-history restoration fixes remain in place.
- Supplier PO TXT now has six columns exactly: `No | Item Name | Specs / Part Number | Q'ty | Unit Price | Amount`, one line per saved PO item, an ASCII separator, and `TOTAL AMOUNT: ...`.
- The TXT uses the explicit source `Item name`, `Item code`, `SPECS`/`Specs`, quantity and selected buying price; it never guesses product data. Explicit item codes are appended to names only when not already present; a missing name falls back to the explicit code.
- TXT descriptions are normalized to one line, internal vertical bars changed to `¦`, and columns aligned with awareness of wide East Asian Unicode.
- Streamlit and Next.js/Vercel produce identical TXT for the six-item supplied sample (total: 542 RMB).
- The XLSX supplier PO formatter, template handling, uploads, and database schema were not changed in this revision.

## Upload to GitHub

Do not upload a ZIP as a single file in the source repository and do not put a second nested `APL-CRM-main` directory into the repository. Extract locally, then copy files into the root of the GitHub repo (the folder containing `streamlit_app.py`). Keep the existing relative directories. Use a new Git branch and compare the repository's latest changes before replacing files.

If the previous `APL-CRM-20261101-PO-QUOTE-RESTORE-FIX.zip` was **already deployed**, update only these **two files** from the final package:

- `streamlit_app.py`
- `web/lib/poFile.ts`

If GitHub still contains the **original** source (before the quote history fix), use the cumulative PATCH-FROM-ORIGINAL package, which includes these seven source files:

- `streamlit_app.py` (existing, replace)
- `po_quote_identity.py` (new, add)
- `web/api/_po.py` (replace)
- `web/api/_fn_po_read.py` (replace)
- `web/api/_extract_q.py` (replace)
- `web/api/_po_quote_identity.py` (new, add)
- `web/lib/poFile.ts` (replace)

The full source archive is supplied as an alternative when GitHub has not acquired changes since the supplied source snapshot; do not indiscriminately overwrite newer independent changes.

After upload, allow Streamlit / Vercel to redeploy, then confirm supplier PO TXT and XLSX for a known saved PO. Existing previously-generated TXT files in Google Drive are **not** retroactively rewritten; regenerate the supplier PO output to obtain the new TXT.

## Offline verification

- `python -m pytest -q tests`: **21 passed**.
- Python syntax compilation: **33 Python modules passed** (including the two tests).
- TypeScript/TSX transpile syntax smoke test: **125 modules passed**.
- Both TXT generators produced **identical** six-item output: `TOTAL AMOUNT: 542`.
- VND total formatting, Unicode, pipe sanitization, code duplication and missing-name fallbacks tested.
- Compared with the previous quote-restore archive: only `streamlit_app.py` and `web/lib/poFile.ts` changed; `streamlit_app.py` AST difference is only `supplier_po_text`, and the rest of `web/lib/poFile.ts` is unchanged.

## Limits of testing

These are **offline regression, source and syntax tests**. No live authenticated Streamlit/Vercel/Supabase integration test was run; the test results do not prove all UI tabs work on production. Real PO generation and all-tab UI acceptance tests require a deployed staging environment with nonproduction test data.

## Manual acceptance checks (staging only)

1. Load a saved quote into Sales › PO Management. Confirm existing saved prices, cost rates, supplier, leadtime, and formulas appear and no valid item displays `New Item`.
2. Create a supplier PO for sample items; download TXT and verify six columns, quantities, prices, and `TOTAL AMOUNT`. Verify files in the expected Drive folder.
3. Download the supplier PO XLSX and compare formatting/template with the previous version.
4. Check the other tabs' normal read, search, and save functions using safe staging records; do not confirm a live purchase or overwrite production records during a test.
