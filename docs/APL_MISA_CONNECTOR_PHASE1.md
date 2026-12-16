# APL MISA CONNECTOR — phase 1 (2026-12-16)

Status: staging candidate, simulation only, NOT connected to AMIS. No current
financial formula, database schema, existing UI or deployment is changed.

## Audit evidence

Repository: alextranmaster01/APL-CRM; `staging` exists.
- `erp_misa_offline.py` on main and staging: same blob
  `0f16410178aab6e7eaf3f8fcac8301d5990fcaf5`. Produces delivery delta rows,
  excludes reversals, rejects duplicate source IDs and invalid quantities,
  exports Excel explicitly for reconciliation only. Existing tests:
  `tests-erp/test_misa_offline.py`.
- Main code search: `web/app/api/sku-misa/route.ts` exports CRM SKUs not synced;
  `web/api/_md.py`, `web/lib/mdImport.ts` implement MISA partner/stock imports;
  `erp_dashboard_kpi.py` aggregates existing values. These are code-level
  observations, not proof of production functionality. No Vercel changes.
- Rust: no APL ERP Rust repository returned from authenticated GitHub installation
  search; Windows project tree not mounted. No Rust audit or compile claimed.
- Official AMIS sources:
  https://developer.misa.vn/productsmisa/AMISKT
  https://actdocs.misa.vn/g1/graph/ACTOpenAPIHelp/index.html
  https://www.misa.vn/154117/tai-lieu-huong-dan-tich-hop-amis-ke-toan-doanh-nghiep/
  MISA describes app_id, company connection code, token and callback registration.
  Detailed endpoint/schema documentation was inaccessible through retrieval.
  Do not guess API URLs, parameters, authentication or callback signature.

## Phase 1 implementation

`erp_misa_connector.py`: pure Python delivery candidate validator and persistent
SQLite simulation outbox. Records are not accounting vouchers. No HTTP client,
token storage, callback endpoint, posting or production approvals. Unit tests
exercise explicit mappings, existing delivery adapter, decimals, duplicate
requests, changes in target dataset, approval gate, restart, uncertain outcome
and competing claims. Run:

    python -m unittest discover -s tests-erp -p 'test_misa_connector.py' -v

## Shared architecture direction (Python + Rust)

Use one office/server-side AMIS gateway with one central PostgreSQL outbox and
shared source-ID mapping; desktop Rust cache is offline-first SQLite, replays to
central service when connected. Python Streamlit calls central service, not a
separate MISA writer. Local simulation SQLite is NOT the central outbox and
does not guarantee cross-device deduplication. No secrets in desktop clients,
GitHub, source code or chat. No production data copied to simulation.

Draft contract apl.misa.delivery.v1 (internal only; not AMIS contract):
- tenant = explicit AMIS accounting dataset; entity = explicit ERP legal entity.
- source_key = immutable ERP delivery batch/line identity, shared by both
  platforms; preserve ID across migration, or build verified mapping.
- delivery_date ISO YYYY-MM-DD; delivery_ref; po_ref; customer_code; sku_code;
  warehouse_code; unit_code; quantity = canonical positive decimal string,
  at most 9 decimal places, upper order bound 10^16.
- All fields mandatory; no financial values calculated by phase 1.
- Existing source with changed payload/target is conflict, not another voucher.
- Source key must be globally unique within a central migration namespace.
  For multiple independent datasets create stable namespace and validate mapping.
- Approval and claim are simulated; outcomes are synthetic SIM: IDs.
- No retry for uncertain state or abandoned in-flight claim until reconciliation.
- Production must use ACL, distinct approver identity, audit logs, durable
  job claims, authenticated callback verification, safe lookup/reconciliation,
  verified idempotency semantics and retention policies; none implemented here.

## Capability matrix and next gates

| Capability | Existing evidence | Phase 1 | Remaining |
|---|---|---|---|
| Customer/supplier/SKU mapping | partner imports, SKU export | explicit sample mapping required | actual API list/upsert + conflict policy |
| Delivery / stock | offline delivery reconciliation | validated source line + simulated state | group lines into correct business document, verify prior posting |
| Purchase, sale, return, expense | ERP modules exist | not implemented | accountant-approved document mapping, tax/account codes, unique IDs |
| Receipts, payments, balances | ERP dashboard uses existing totals | not implemented | verify read scope against AMIS docs and entitlement |
| Invoice | not verified | not implemented | confirm product/API entitlement; never automatically issue |
| Rust | no repo mounted | internal shared schema specified | source access, implement adapter, parity and build |
| Connection / access token / callback | official overview only | not implemented | sandbox/app details, full API docs, verified test dataset, secrets setup |
| STAGING server | staging source branch exists | candidate only | CI, environment deployment, wider regression, test dataset E2E |
| MAIN | unchanged | blocked | written acceptance after STAGING and accountant reconciliation |

Do not convert a PO or delivery line into booked revenue, create two vouchers for
one stock movement, modify Profit/GAP/Commission/Management Cost, or overwrite
posted accounting data. MISA is source of truth for posted accounting facts;
ERP remains source of operational facts and management calculations.

Next: obtain Rust source, MISA official API schema + permissions + test tenant,
register callback with fixed HTTPS host, validate company/dataset mapping, build
central PostgreSQL outbox and authenticated gateway, implement one read-only
catalog flow, then one accountant-approved test voucher lifecycle, then
reconcile callback and report from MISA, then expand in controlled increments.
