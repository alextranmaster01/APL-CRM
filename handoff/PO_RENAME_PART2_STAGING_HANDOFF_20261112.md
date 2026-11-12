# APL-CRM — Customer PO linked rename, Part 2 (2026-11-12)

## Status / environment

- Source: user's APL-CRM-main.zip plus prior Part 2 safety patch; see `streamlit_app.py`, `sql/PO_UNIFIED_DOSSIER_V4.sql`.
- Updated: `streamlit_app.py`, new atomic RPC `sql/PO_RENAME_LINKED_CUSTOMER_ATOMIC_V4.sql`, tests.
- Supabase **APL-CRM-STAGING** project `qxmmqwrnbfibhvdimusl`: final RPC migration installed and tested. **MAIN/production not modified by this handoff**.
- Staging migrations (applied during debugging): `apl_customer_po_rename_atomic_guarded_v1`, `apl_customer_po_rename_follow_rekey_v2`, `apl_customer_po_rename_json_cast_v3`, `apl_customer_po_rename_multiref_guard_v4`. Final source of truth is `PO_RENAME_LINKED_CUSTOMER_ATOMIC_V4.sql`, not earlier revisions.

## Functional change

- Customer PO manager uses `preview_rename_customer_po` and `rename_customer_po` with `crm_rename_linked_customer_po(..., p_dry_run=...)`.
- Stock-only rename keeps legacy RPC intentionally, not the customer PO linked RPC.
- RPC accepts exact `(customer, old PO)`, validates new PO collisions/aliases, locks and writes the permitted customer-owned PO refs, rewrites derived `crm_po_follow.follow_key` from the exact SHA1 formula, and records a durable registry/alias/change log in one database transaction.
- No price, tax, quantity, payment value, invoice total, or supplier PO is changed.
- Dangerous cases are explicitly rejected, NOT silently rewritten: multiple POs embedded in one cell, customerless PO references, historical quotation/customs/projects strings, ambiguous supplier tracking, or unexpected schema references.
- Extra UI audit/cache errors after a confirmed DB commit are best-effort so the UI does not incorrectly report a rollback.

## Verified

- `python -m py_compile streamlit_app.py` PASS.
- `pytest -q tests/test_po_rename_atomic_contract.py tests-erp/test_erp_po_hub.py tests-erp/test_erp_guardrails.py tests/test_company_expenses_ledger.py`: 42 passed, 11 subtests passed.
- Staging RPC dry-run 30 sample POs: 29 PASS, 1 blocked for ambiguous history on prior version; final V4 tests below supersede.
- Staging final migration: 40 sample linked POs executed inside exception-controlled subtransactions to verify exact customer lines and follow rows, then deliberately rolled back: **36 successful updates with verified postconditions and rollback, 4 correctly blocked** (3 multi-PO documents, 1 ambiguous history).
- Post-test residue: 0 customer orders, 0 PO-follow records, 0 registry rows, 0 audit rows from E2E suffix/actor.
- RPC grants: anon=false; authenticated=false; service_role=true; helper anon=false.

## Hard limits: NOT production acceptance

- No browser-based, deployed Streamlit UI walkthrough yet. Code QA + Supabase SQL E2E are not evidence of UI deployment.
- MAIN has not been updated by this package. Do not assume production status.
- 4/40 sampled POs were **intentionally not renamed**. A custom reconciliation workflow is needed for their multi-PO/ambiguous history cases; bypassing guards would risk silent data corruption.
- Security advisors reported existing broader staging RLS/no-policy informational notices; they were not altered as part of this scoped fix.
- If deploying elsewhere, apply only the **V4** migration on a schema-matched staging database, then run the 40-case rollback suite before promoting.

## Usage

1. Install the V4 SQL in staging (already installed in staging named above).
2. Deploy this source on a staging Streamlit branch and authenticate an authorized user. Verify customer PO preview and password confirmation for an allow-listed test PO.
3. Check Tracking, supplier order, cost, financial ledgers, document rows, quote links, and `crm_po_change_log` against the exact customer + PO identity.
4. Promote to MAIN only after interactive UI acceptance and production backup.
