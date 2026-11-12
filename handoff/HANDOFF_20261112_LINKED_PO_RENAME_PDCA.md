# HANDOFF 2026-11-12 — Linked customer PO rename PDCA

## Scope and data safety
- MAIN / CRM FOR 100 PEOPLE was queried READ ONLY. No production updates.
- Target: customer `4P HP`, old `PO 2611-59 Apollo`, desired `HP-APOLLO-2611-59`.
- MAIN records: 2 customer order rows, 2 supplier rows, 1 tracking, 2 follow, 2 shared history, 1 PO file. Case mismatches exist between customer PO display and supplier PO references.
- Original UI uses `crm_rename_unlinked_stock_po` for a persisted customer PO, which correctly refuses because its matching stock rows do not exist.

## Changes
- `sql/20261112_linked_customer_po_rename_DRAFT.sql` adds a separate atomic server-only customer-PO RPC with locks, collision checks, a stable PO identifier, change log, linked-table updates and fail-closed handling for customs/project/embedded references.
- `erp_customer_po_rename.py` separates authorization, password error, confirmation error and backend-only RPC invocation.
- `tests-erp/test_customer_po_rename_auth.py` provides five Python unit cases (not yet executed in an imported local repo).
- The earlier merged PR #215 includes routing guard and six cases.

## Verified on Supabase STAGING using BEGIN ... ROLLBACK
1. Function compiles.
2. Synthetic customer + supplier orders rename transaction and change-log assertion passed.
3. Case-variant old PO in supplier order correctly renamed.
4. Six linked datasets (customer, supplier, follow, tracking, shared history, PO file) all updated in the same transaction.
5. Duplicate target is rejected and old PO retained.
6. Post-rollback query: zero fixture records and zero deployed RPC functions.

A staging test exposed a JSON/text type error in quotations log preflight; fixed by casting JSON to text before passing linked test. No saved database changes.

## Release blockers — DO NOT MERGE TO MAIN
- Streamlit `streamlit_app.py` is ~1.4MB. Connected GitHub file API returns empty content / oversized raw failure. Cannot safely integrate module into the live UI without a faithful full-file edit, local or Work browser environment.
- Python unit tests have NOT been executed in the repo runtime.
- Need expanded end-to-end fixture matrix (unmatched/cross-customer references, customs, projects, payments, concurrency, rollback-on-update-failure), audit coverage, release review.
- Need to confirm staging deployment version relative to main; staging branch currently diverges significantly from main.
- Authenticate session user via existing Streamlit hash function; do not log plaintext password. Rotate previously disclosed password.
- If full source becomes available, remove ambiguous stock-only rename UI for persisted customer POs and wire the verified adapter; after passing E2E and QA, deploy with rollback plan.

## Current position
Draft PR only. MAIN unchanged. No approval to auto-merge this PR.
