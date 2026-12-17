# APL-CRM/ERP Backend API (Chặng 1)

FastAPI bọc **nguyên văn** hàm nghiệp vụ của mã Streamlit gốc `..\frontend` (chỉ đọc, không sửa).

- `legacy_loader.py`: đọc AST của `streamlit_app.py` / `streamlit_tab_*.py`, lấy đúng đoạn mã gốc của hàm cần dùng + phụ thuộc, exec trong namespace riêng. Không viết lại công thức.
- `main.py`: các endpoint REST, CORS mở cho mọi origin.
- `verify_against_original.py`: đối chiếu API với hàm gốc nạp độc lập (bộ nạp kiểm toán `frontend/tests-audit/_load.py`).

Chạy: `START_API.bat` (hoặc `..\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000`). Tài liệu: http://127.0.0.1:8000/docs

PDF: hàm gốc `xlsx_to_pdf` cần LibreOffice (`C:\Program Files\LibreOffice`). Chưa cài -> endpoint `format=pdf` trả 503.
Google Drive: dùng `frontend/.streamlit/secrets.toml` (chỉ đọc) như app gốc.
