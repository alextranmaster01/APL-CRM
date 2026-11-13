# T02 – Phân bổ cước/phí

Streamlit là nguồn công thức; `_ecus.py` được sinh lại bằng lệnh ở đầu file. Web gửi cách chia và các số tự nhập tới Python, không tính công thức thứ hai bằng TypeScript.

- `kg` mặc định: giữ kết quả KG đã kiểm toán, gồm chia phần dư lớn nhất.
- `qty`: chỉ dòng SL > 0 tham gia; `value`: chỉ trị giá tính thuế **VND** > 0 tham gia, không trộn nguyên tệ.
- `manual`: `manual_values` tương ứng thứ tự dòng; `manual_unit="amount"` (VND) hoặc `"percent"`. Kiểm tra tổng bằng Decimal, sai thì báo chênh lệch và dừng trước khi ghi DB.
- Cách mới chia nguyên đồng rồi dồn phần lẻ vào dòng có phần chi phí lớn nhất. Tổng cơ sở bằng 0 báo lỗi. Tổng phí âm/NaN/Infinity, tự nhập âm hoặc thiếu dòng đều bị từ chối.
- UI Streamlit và Kiện hàng & HQ trên web có ô chọn cách chia, chỉ hiện cột tự nhập khi chọn manual. Web cho nhập tổng phí tới từng đồng. Kết quả lưu vào các cột cũ, audit có cách chia/đơn vị/tổng tiền. Không có SQL mới; chưa chạy migration mới vẫn dùng được. Chọn lại KG để dùng cách cũ.

## Kiểm tra

```sh
PYTHONUTF8=1 python -m pytest tests-audit tests-erp -q
cd web
npm ci --offline --no-audit --no-fund
npm run build
```

Đã chạy trên Python 3.11: **4096 passed, 12 skipped có sẵn, 1226 subtests passed**. Không thêm skip/xóa test. Bộ phân bổ có **35 passed**, kiểm tra 4 cách, 0/âm/rỗng, 99%/101%, 1.000.001 chia 3, đa tiền tệ VND quy đổi, sửa và đưa phí về 0, parity Python nguồn/web và endpoint preview/manual. Tính phân bổ không dùng ngày; ngày ngược được giữ nguyên trong test parity. `tests-erp/test_sti_reference_visual_100.py` đăng ký đúng hàm `allocate_freight` vào danh sách thay đổi có chủ đích hiện có; kiểm tra quyền/menu và các hàm khác giữ nguyên.

`npm ci` từ cache và build production/TypeScript đều qua. Không đụng công thức báo giá nên không cần chạy `tests-parity/run.sh` theo điều kiện T02.

## Trình duyệt và ảnh

Sau build, chạy từ gốc repo (cần Playwright và Chromium đã cài):

```sh
T02_PYTHON=python T02_PLAYWRIGHT=/path/to/playwright CHROME=/path/to/chrome node tests-audit/t02/ui-smoke.cjs
```

Script chạy Next production trên localhost:3112, dùng MOCK và cookie chỉ dành cho test. File ECUS được thay bằng fixture parser; các phép chia gọi `_ecus.allocate_freight` thật bằng Python. Kiểm tra KG mặc định, 99% chặn lưu, 100% cho lưu, gửi 4 cách qua server action và tổng đúng 1.000.001 VND. Không kết nối/ghi DB hay upload Drive thật; chưa xác nhận lưu trên staging thật.

- [99%: báo thiếu và khóa lưu](evidence/manual-99.png)
- [100%: cho phép lưu](evidence/manual-100.png)
- [Kết quả 4 cách](evidence/allocations.jsonl)
- [Log pytest đầy đủ](evidence/pytest.txt)

Các file T01 đang sửa trong workspace không thuộc commit T02.
