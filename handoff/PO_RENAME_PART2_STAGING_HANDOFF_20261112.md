# Linked customer PO release gate — 12 November 2026

## Decision: NO GO

PR #217 remains draft. MAIN and production database have not been changed.
The user prefers deleting/recreating an incorrectly entered PO if rename risks
existing software behavior. This is not authorization to delete a specific PO.
No PO was deleted, recreated, or permanently renamed during this session.

## Actual revisions

- PR originally contained SQL V5 and a stale V4 handoff.
- Recovered V6 from staging, including indexed `crm_shared_history.quote_no`
  updates while preserving immutable `config_data` snapshots.
- Reproduced a V6 bug: destination-only rows were not checked for new-number
  collisions. The minimal rollback probe accepted an existing history identity.
- V7 rejects collisions in every mapped destination, checks aliases under table
  locks, also locks progress events, and validates derived follow keys in preview.
- V7 uses PostgreSQL NFD normalization for the Python follow-key normalization.
- Existing served-follow immutability prevents identity changes after delivery.
  V7 now rejects these in preview. That protection was not disabled or weakened.
- Only `sql/PO_RENAME_LINKED_CUSTOMER_ATOMIC_V7.sql` is the release candidate.
  The SQL assumes the existing registry, aliases, audit and mapped-table schema;
  it is not a bootstrap migration for an empty database.

## Fresh evidence

Staging project: `qxmmqwrnbfibhvdimusl`.
V7 migrations: `apl_customer_po_rename_destination_collision_v7` and
`apl_customer_po_rename_v7_served_preflight`.

- 40 current sample PO rollback cases: 18 PASS, 22 BLOCKED, 0 unexpected failures.
  All 22 blocked samples have delivered/partially delivered follow rows. Earlier
  references to 36 PASS / 4 BLOCKED do not describe the current protected schema.
- For each successful case, all 21 mapped tables were compared: no old refs,
  unchanged non-reference fields including money/quantity/date and history JSON,
  unchanged unrelated rows, and durable change log present inside the transaction.
- Full snapshots of all 21 mapped tables plus registry/aliases/change log matched
  after every deliberate rollback. No surviving fixture rows.
- Five targeted database guard tests PASS: collision in preview and commit,
  served-row protection in preview and commit, invalid follow key in preview.
- RPC/helper privileges: anon=false, authenticated=false, service_role=true.
- Focused Python suite: 68 PASS, 15 subtests PASS (includes workflow and expense tests).
- Broader first offline run: 3,988 PASS, 1 SKIP, 1,214 subtests PASS; three failures.
  One missing local `origin/main` history; one initially absent `web/lib/progress.ts`
  (restored); one stale staging-environment string assertion (replaced with four
  actual evaluations of the existing staging/database mismatch guard).
- Historical visual suite cannot collect locally without historical Git objects.
  The CI checkout retains full history; these checks must not be skipped to merge.

## Real Streamlit verification

URL: https://apl-crm-test.streamlit.app/ (session token deliberately omitted).
User authenticated an Admin/Director session. Current staging source is
`1e93ed58412b12f89fe39eb035f397df741bb8eb` and already contains the same linked
RPC/preflight UI as PR #217; the earlier statement that deployed UI was stock-only
is stale. Browser navigation reached PO management, rename search, explicit result
selection and the final-number form. Preview for TEST-R-PO140 returned 33 refs.
An unauthenticated commit was not attempted. No successful browser save/rename or
post-commit cross-tab UI acceptance has been claimed.

## Remaining mandatory gates

1. CI must pass on the exact updated PR SHA, including full historical checks,
   app startup and navigation smoke. The previous SHA had no Python Actions runs.
2. Product decision needed for served POs: retain current identity lock, or design
   and independently verify a narrowly authorized identity correction transaction.
   Never disable served/financial protection to force a rename.
3. Complete browser save and cross-tab verification on disposable staging data
   only if the rename release is still wanted. Read-only preview is not acceptance.
4. Production: verify recoverable backup, full schema/trigger compatibility,
   migration and role checks before deployment. Production currently lacks both
   linked RPC and fold helper; it was inspected read-only, not migrated.
5. Deleting/recreating a linked PO is not an alternative safe migration. Existing
   `crm_recovery.plan_delete` closes over supplier orders, delivery, payments,
   quote/history and other children; documents are soft-deleted. Recreating only
   the customer PO cannot recreate those business records automatically.

## Repeatable staging checks

- `sql/TEST_PO_LINKED_RENAME_ROLLBACK.sql` — 40 rollback cases, all-field invariants.
- `sql/TEST_PO_LINKED_RENAME_GUARDS.sql` — minimal guard regression fixtures.
- Never run these write/rollback suites on production as an acceptance shortcut.
