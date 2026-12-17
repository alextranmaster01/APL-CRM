# ERP Offline – Web Grid (giao diện bản LOCAL SERVER)

Thư mục này là phần riêng của bản ERP Offline (máy chủ nội bộ), đưa lên Main để hai bên giữ cùng một nguồn.

| Thư mục | Vai trò |
|---|---|
| `backend_api/` | FastAPI (cổng 8000, dịch vụ ERP_Backend). Nạp **nguyên văn** hàm nghiệp vụ của app Streamlit qua `legacy_loader.py`, phục vụ Web Grid ở `/grid/`. |
| `web_grid/` | Giao diện Web Grid (Báo giá, Quản lý PO, phase-one: Kho hàng / Master data, phase-two: Tracking / Giao nhận & sửa chữa). Font Inter lưu cục bộ, không CDN. |
| `phase_one_ui/` | Mã nguồn bản dựng `web_grid/phase-one` (React + AG Grid, `npm run build`). |
| `sql_local/` | SQL chỉ chạy trên DB local `apl_erp` (quyền cho client gateway). |

Ở gốc repo: `erp_web_grid_embed.py` + `erp_web_grid_bridge/` nhúng Web Grid vào các tab Streamlit.

## Bật / tắt
`erp_web_grid_embed.web_grid_enabled()` chỉ bật Web Grid khi:
- có `backend_api/main.py` nằm cạnh thư mục chứa app (bố cục máy LOCAL SERVER: `frontend/` + `backend_api/`), hoặc
- đặt `APL_WEB_GRID_URL` / secrets `web_grid_url`, hoặc `APL_WEB_GRID=1`.

`APL_WEB_GRID=0` ép tắt. Trên Streamlit Cloud (Main) không có backend nên Web Grid tắt, các tab giữ nguyên giao diện Streamlit gốc.

## Chạy backend từ repo này
```
cd erp_offline/backend_api
set APL_FRONTEND_DIR=<đường dẫn gốc repo>
python -m uvicorn main:app --port 8010
```
