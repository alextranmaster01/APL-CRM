// PO khách (user 01/11): mỗi dòng ghi hàng CÓ LOGO không + KHAI BÁO HQ bằng phương án nào. Giống Streamlit LOGO_OPTS / CUSTOMS_PROVIDERS.
// Lưu db_customer_orders/db_supplier_orders (has_logo, customs_method) -> Kiện hàng lấy làm "Đơn vị khai báo" mặc định.
export const LOGO_OPTS = ["Có logo", "Không logo"];
export const CUSTOMS_PROVIDERS = ["DHL", "OZ", "SH", "HABA", "HANKYU", "TT/AA", "FMA", "Local", "Other"];
/** Số dòng chưa chọn Logo / Khai báo (po_missing_logo_decl). */
export const missingLogoDecl = (rows: { logo?: string; customs?: string }[]) =>
  rows.map((r, i) => (LOGO_OPTS.includes(String(r.logo ?? "")) && CUSTOMS_PROVIDERS.includes(String(r.customs ?? "")) ? 0 : i + 1)).filter(Boolean);
