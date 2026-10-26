-- Số PO NCC kín (26/10/2026): mỗi số PO NCC chỉ 1 dòng tracking -> DB chặn trùng tuyệt đối (app đã tự kiểm, đây là chốt chặn cuối).
-- Nếu báo lỗi "could not create unique index" = đang có PO NCC trùng: chạy câu SELECT dưới để xem, xoá dòng thừa rồi chạy lại.
-- select upper(po_no), count(*) from crm_tracking where order_type = 'NCC' group by 1 having count(*) > 1;
create unique index if not exists ux_crm_tracking_po_ncc on crm_tracking (upper(po_no)) where order_type = 'NCC';
