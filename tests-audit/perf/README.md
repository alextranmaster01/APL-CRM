# Đọc DB nhanh, giữ nguyên kết quả — 13/11/2026

Mốc so sánh: `5650cd15eb30cc3282e01307617c6c3d7aa10cd9` (ZIP APL-CRM-main). `baseline-db.ts` giữ nguyên db.ts gốc. Runner phục hồi đúng 4 biểu thức tìm ID trong invoices/progress/supPay và kiểm SHA-256 từng module bằng `baseline-hashes.json` trước khi chạy bản gốc.

## Kết quả đo

Supabase giả trong RAM, 2.505 phiếu, phân trang 1.000 dòng, độ trễ 3 ms/lượt. Trung vị 7 lần, có tính chi phí chuyển JSON và sao chép kết quả, đã nạp module trước khi bấm đồng hồ. Đây là số đo mock, không phải độ trễ Supabase/Vercel thật hoặc toàn bộ thời gian tải trình duyệt.

| Luồng | Trước | Sau | Lượt đọc trước → sau | Dòng truyền trước → sau |
|---|---:|---:|---:|---:|
| Dữ liệu hóa đơn: invoices + waiting + urgentWait + dueDate + supPay | 517,06 ms | 441,01 ms | 14 → 8 | 7.524 → 2.514 |
| Tìm phiếu ID 2.505 qua loadTarget | 41,11 ms | 13,39 ms | 3 → 1 | 2.505 → 1 |

Số liệu gốc: `results.json`. Tương ứng nhanh hơn khoảng 14,7% và 67,4% trong phép đo này. Thời gian phụ thuộc máy; số lượt đọc và số dòng là điều kiện kiểm tra ổn định.

## Kiểm tra

Từ thư mục gốc repo:

```sh
cd web && npm ci && npm run build
cd ..
PYTHONUTF8=1 pytest tests-audit tests-erp -q
node tests-audit/perf/read-equivalence.mjs --measure
node tests-audit/perf/rsc-smoke.cjs
```

PowerShell: dùng `$env:PYTHONUTF8='1'; pytest tests-audit tests-erp -q`. Python mặc định của máy này thiếu pytest; dùng pytest của Python 3.11 đã có đầy đủ dependency. ZIP không có lịch sử Git: đã tải đúng object từ GitHub, kiểm từng SHA và khôi phục nhánh cùng mốc lịch sử mà các test cũ yêu cầu; không sửa test để né điều kiện Git.

- `npm ci` và `npm run build`: pass, Next.js 14.2.15.
- Toàn bộ pytest: **4.074 passed, 12 skipped có sẵn, 1.226 subtests passed**, không có test fail. Không thêm/sửa skip hoặc xóa test. Log: `pytest-full.txt`.
- `test_h_perf_equivalence.py` cùng test mới: **37 passed**.
- Runner so JSON output, lỗi, payload ghi và audit: tất cả khớp. Có ca 0, âm, rỗng, VND/USD/RMB, sửa/hủy, ngày nhận tiền trước ngày giao/hóa đơn; biên 999/1.000/1.001/2.505 dòng; lỗi mạng thử lại; ID không tồn tại/NaN/Infinity; tắt tối ưu; MOCK.
- RSC smoke chạy bản production với Supabase HTTP giả, hai user A/B liên tiếp: HTTP 200, mỗi request chỉ đọc crm_payments một lần, request B thấy dữ liệu mới của B. Script chỉ ghi dữ liệu giả trong RAM.
- Không sửa công thức báo giá nên không cần chạy `tests-parity/run.sh` theo điều kiện của task. Không sửa UI nên không có ảnh thay đổi giao diện.

## Phạm vi và vận hành

- `web/lib/db.ts`: fetchOne/fetchWhere, cache Map theo request React Server Components; route có thể mở scope riêng bằng withReadCache. Không có Map dữ liệu dùng chung user/request. Lỗi không lưu cache; mỗi lần trả bản sao riêng. Transport Supabase dùng no-store, xóa cache trước/sau ghi, kể cả RPC và client đã được giữ trong biến.
- `web/lib/invoices.ts`, `progress.ts`, `supPay.ts`: đổi đúng 4 lần tải bảng rồi tìm một ID. `.find` trên danh sách đã cần tải để hiển thị vẫn giữ nguyên. PO/tên/trạng thái/deleted vẫn xử lý ở client. Giữ select `*` vì các dòng trả về còn được dùng bởi nhiều hàm.
- Streamlit đã có `_RUN_CACHE`, `_read_table_shared`/CACHE_TTL và `_QueryProxy` vô hiệu cache + tăng phiên bản sau ghi. Giữ nguyên nguồn để không chồng cache; test mới kiểm insert/update/delete thực sự xóa cache và tăng phiên bản. Không cần sinh lại file Python tự sinh.
- Tắt đọc theo ID và cache mới bằng `CRM_READ_OPTIMIZATIONS=0`, khởi động/deploy lại web. Khi tắt, đường đọc quay về tải bảng + Number(r.id) như cũ; transport vẫn no-store để không lưu dữ liệu giữa request.
- SQL tùy chọn: `sql/20261113_index_tang_toc.sql`, chạy staging trước theo CHAY_TREN_STAGING.md, kiểm rồi mới main theo CHAY_TREN_MAIN.md. Chỉ thêm index ID khi chưa có khóa chính/index phù hợp; DB chuẩn có khóa chính sẽ không tạo trùng. Chưa chạy DDL trên DB thật; app không phụ thuộc file SQL mới.
