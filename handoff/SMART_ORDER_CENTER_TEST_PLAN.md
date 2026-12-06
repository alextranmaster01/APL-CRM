# APL Smart Order Center — isolated prototype

This branch is intentionally NOT deployed or merged. Production data is untouched.

## New rule engines
- Python: `order_intelligence.py`
- Vercel/TypeScript: `web/lib/orderIntelligence.ts`

Both are read-only, have no AI/network calls, and require explicit ISO date input. They are not yet connected to the existing Tracking screens. The UI currently uses mixed date formats and must normalize dates before invoking these functions.

## Issues found in existing Vercel code (review required)
- `web/app/(app)/tracking/page.tsx`: the visual table uses `rs.slice(0, 500)` without pagination; other records are invisible.
- `web/lib/track.ts`: some writes use `.eq("po_no",po)` alone, which can be unsafe if the value is not globally unique.
- `web/lib/delivery.ts`: some write paths identify tracking by PO without customer, so audit composite keys and affected row count.
- `web/lib/delivery.ts`: a failing `crm_po_follow` read is converted to an empty list; distinguish DB failure from genuine emptiness.

## Production safety gates
1. Inspect identity keys and RLS before modifying writes.
2. Compare Streamlit and Vercel feature parity with a frozen synthetic dataset.
3. Test partial delivery, overlapping codes, missing ETA, AWB, failed DB, and >500 rows.
4. Verify both platforms against a separate TEST database; Google Drive test folder alone is not isolation.
5. Preview deploy only, then human approval before any merge.

Do not treat prototype code as production tested.
