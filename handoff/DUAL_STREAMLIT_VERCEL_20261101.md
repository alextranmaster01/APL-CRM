# Dual Streamlit–Vercel | Baseline audit — 2026-11-01

## Scope
- Streamlit production source: `streamlit_app.py`.
- Next.js/Vercel source: `web/` (Vercel root directory must be `web`).
- Database: existing Supabase project; do not expose service credentials to browser.
- **Never** run mutating parity tests against production records.
- Zero incremental paid AI/API services; deterministic rules first.
- Shared MEGA root/folder structure remains untouched.

## Verified from repository inspection
- Streamlit source exists, and Next.js 14 React web app exists in the same repository.
- Web routes include quotes, PO management, tracking, delivery, invoices, supplier payments, warehouse, projects, reports, user management.
- Existing parity test entry points: `tests-parity/run.sh`, `py_side.py`, `run.mjs`.
- Existing handoff dated 2026-10-31 says browser app has not completed real-data end-to-end acceptance testing.
- These observations are **source inspection**, not a claim of passing live tests or successful deployment.

## Critical architecture decision
Do **not** independently reimplement high-risk business rules in two UIs without parity tests. Share specification and deterministic test fixtures; Python and TypeScript implementations must agree on:
- financial quote totals, tax, costs, commissions;
- PO identity and duplicate warnings;
- authorization (especially margins and procurement prices);
- delivery quantity and single confirmation point;
- invoice reconciliation and audit history.

## Mandatory safety gates before real-data test
1. Create dedicated test database/schema/project (preferred: separate Supabase project) and separate Google Drive test folder.
2. Configure independent test credentials. Never reuse production write credentials in test deployment.
3. Confirm Streamlit and Vercel both point to test endpoints.
4. Seed **sanitized** fixtures, including two customers with overlapping PO number, duplicated line items, partial deliveries, rejected quote, cancelled PO.
5. Verify authorization matrix by roles and data visibility before enabling writes.
6. Run reproducible parity tests and capture pass/fail counts for every function.
7. Smoke test deploy on both hosts; log exact URLs, commit hashes, and environment identifiers.
8. Only then consider enabling production writes behind explicit acceptance gates and rollback.

## Initial parity coverage matrix
| Module | Streamlit | Vercel route | Testing status |
| --- | --- | --- | --- |
| Quotes & calculation | streamlit_app.py | /quotes, /quotes/new | Existing parity harness; not rerun here |
| PO | streamlit_app.py | /pom, /po | Not yet verified live |
| Tracking | streamlit_app.py | /tracking | Not yet verified live |
| Delivery | streamlit_app.py | /delivery | Not yet verified live |
| Invoices/documents | streamlit_app.py | /invoices | Not yet verified live |
| Supplier payments | streamlit_app.py | /suppay | Not yet verified live |
| Warehouse | streamlit_app.py | /kho | Not yet verified live |
| Projects | streamlit_app.py | /projects | Not yet verified live |
| Roles/users | streamlit_app.py | /users | Not yet verified live |

## Phase order
A. Audit routes, DB read/write operations, and role protections.
B. Expand parity tests for PO, tracking, delivery, invoices (existing quote harness as model).
C. Fix critical defects on isolated branch with executable tests.
D. Stage both apps on isolated test data and run browser acceptance tests.
E. Release via reviewed PR and monitor regressions.

## Hard stop criteria
- Any unexpected production update, delete, truncation, or overwrite path.
- Test credentials resolve to production Supabase project.
- Cross-customer PO identity ambiguity.
- Any difference in protected prices/permissions between UIs.
- Financial calculation mismatch beyond documented rounding rule.
- No verified recovery/rollback for destructive operations.

## Next step
Inspect write paths and permissions in both implementations, expand deterministic parity fixtures, and log evidence of actual builds and tests. This document alone is not acceptance of either deployment.
