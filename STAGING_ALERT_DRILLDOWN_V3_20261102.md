# APL CRM — Alert Drill-down V3 (staging only)

## Core user-flow
1. Click any alert in header bell, Tracking, Today, or Control Center.
2. See the actual, filtered PO/task list (never an inert badge or a five-item truncation).
3. Click a single task to see why it is flagged, due date, owner module and next action.
4. Click `Xử lý ngay` to open the owning module, with PO preselected where supported.
5. A missing field remains `chưa xác minh`; never auto-mark complete.

## Navigation
- Unified alert landing screen: `Trung tâm công việc`.
- Tracking tab default selects: countdown/follow, active/tracking or customs/shipment by alert kind.
- Finance tab default selects: supplier payment/customer payment/document by alert kind.
- Countdown urgency chips now clickable and filter PO list in place.
- Error with Google OAuth must be resolved in staging Secrets; app displays diagnostic and never marks a file saved when Drive is inaccessible.

## Invariants
- All financial calculation functions unchanged.
- No new database tables, migrations, or production writes.
- Existing role/permissions retained; alerts respect accessible modules.
- No duplicate write forms in control center.

## Residual limitations
- Streamlit 1.52 st.tabs default selection occurs on widget creation; existing tab state can remain while on same page.
- Some complex forms still require navigation within their module and may be affected by Google Drive OAuth error; no forced client-side click automation.
- Live device/browser testing and Google OAuth reauthorization must be verified after staging deployment.
