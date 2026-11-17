# HANDOFF 17/11 – Tư vấn kênh nhập khẩu SH / OZ / DHL (thread "Tư vấn chọn kênh nhập khẩu SH, OZ, DHL")
Backup: /mnt/project-files/backup/main_9380842_truoc-tu-van-kenh-nk/ (streamlit_app.py, HUONG_DAN_SU_DUNG.md).

## Mục tiêu (anh Alex)
Gợi ý nên nhập qua SH, OZ hay DHL (SH/OZ thuế NK ≈ 0 + phí ủy thác theo bậc; DHL thuế theo mã HS), có lý do; Đồng ý → tự điền form, không thì người dùng tự chọn trong list kênh có sẵn. Quan trọng: đơn 3-4 triệu đi DHL dễ lỗ → phải cảnh báo.

## Đã làm
- `erp_import_channel.py` (mới): `DEFAULT_TIERS` (bảng phí ảnh anh gửi), `trust_fee` (SH = phí cố định bậc cao nhất + Σ phí/pcs × pcs; OZ = Σ (cố định + phí/pcs) × pcs → khớp ví dụ 2 pcs bậc 25-100tr: SH 600k, OZ 1.200k), `compare` (phí + cước kg hoặc m3 + thuế NK; DHL = phí thông quan + cước max(kg, min) + thuế theo HS, chưa có HS tạm 10%), `advise` (kênh rẻ nhất + lý do + 🔴 LỖ / ⚠️ biên thấp), `ask` (Gemini + Google Search tra cân nặng/HS theo part number, chỉ khi bấm, cache 30 ngày, model không hỗ trợ search → hỏi lại không kèm), `render`.
- PO khách (Quản lý PO, tạo/sửa PO): dòng "🧭 Gợi ý kênh nhập khẩu: X – lý do" + ✅ Đồng ý X (điền cột Khai báo cả PO + ô "Khai báo – áp cho cả PO") ngay trên hàng chọn Logo/Khai báo. Chọn kênh khác: lỗ → báo đỏ, đắt hơn → báo vàng. Expander "Chi tiết so sánh · cân nặng · mã HS": bảng 3 kênh (phí/cước/thuế/tổng/lãi PO sau kênh/biên), ô m3 hàng to, bảng kg/pcs + thuế % sửa tay, ✨ Tìm cân nặng & HS, 💾 Lưu, popover ⚙️ Bảng phí (quyền see_cost).
- Lãi PO sau kênh = Profit(VND) + Import tax + Transportation đang tính trong PO − chi phí kênh (không trừ 2 lần).
- Lưu: bảng phí `crm_settings` key `import_channel_cfg`; cân nặng 1 pcs `crm_settings` key `item_weights` theo customs_key; HS + thuế vào bảng gốc `crm_customs_names` qua `erp_hs_suggest.save` (cùng mục Gợi ý HS). KHÔNG cần SQL mới. Có audit trước/sau.
- docs/HUONG_DAN_SU_DUNG.md: thêm đoạn ở "Nhập và sửa PO khách".

## Điểm nối / conflict đã kiểm
- Dùng chung list `CUSTOMS_PROVIDERS` + cột `DECL_COL` (Khai báo) → Kiện hàng/Invoice(HQ) vẫn lấy mặc định theo PO như cũ; `po_missing_logo_decl` hết báo thiếu khai báo sau Đồng ý.
- HS: ưu tiên đã lưu theo mã hàng (Gợi ý HS, Tracking) → lịch sử tờ khai/IMPORT DATA (`HS.candidates`, điểm ≥ 0.5) → AI. Không đổi thuế NK % dùng tính giá khai/Net Profit.
- Hiệu năng: đọc crm_settings / crm_customs_lines / crm_import_data qua `fetch_all_rows` (cache), memo HS lịch sử theo phiên bản bảng → 0 lần gọi DB thêm mỗi lần bấm. AI chỉ khi bấm.
- Bảo mật: Gemini chỉ nhận part number/tên/specs (e2e kiểm không có khách/PO/giá).

## Test
- tests/test_import_channel.py 9 PASS (bảng phí đúng ảnh, ví dụ 2 pcs, đơn 3,5tr DHL lỗ, nhiều pcs DHL rẻ hơn, thiếu kg/HS, m3, cfg hỏng, AI body/parse/cache/fallback).
- Bộ chung tests + tests-erp + tests-audit/test_*: PASS hết (trừ test ancestor cần lịch sử git đủ – lỗi do clone nông).
- e2e tests-audit/e2e_kenh_nk (serve.py cổng 8593, Gemini giả) 12/12 PASS. Ảnh: project-files audit/kenh_nk_20261117/.

## Lần sau / lưu ý
- Số DHL (cước 250k/kg, tối thiểu 1kg, phí 300k/đơn) là ƯỚC TÍNH – anh cần sửa theo bảng giá DHL thật ở ⚙️ Bảng phí.
- Cột % (vàng 2% / xanh 1.5% / 1%) và HABA/HANKYU (1 tờ khai 50 item 1.400k / 800k) trong ảnh chưa đưa vào so sánh (chưa rõ cách tính).
- Bậc phí theo trị giá MUA 1 pcs; "Nhân phí theo" pcs (mặc định) hoặc dòng hàng – đổi ở ⚙️.
