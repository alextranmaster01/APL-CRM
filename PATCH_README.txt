APL CRM - PO SYNC & QUOTE REUSE PATCH - 2026-11-01

DUNG PATCH NAY THAY CHO APL_CRM_ONE_DEPLOY_SAFETY_PATCH_20261101.zip.
ZIP bao gom cac file cua safety patch truoc va 3 file da chinh moi, khong upload ca 2 ZIP.

Thao tac:
1. Backup GitHub branch truoc khi thay doi.
2. Copy cac file trong ZIP dung duong dan repo, commit/upload MỘT LẦN.
3. Chon 1 item Kho, bam icon sua: PO cua item duoc chon san o form Doi PO dong bo va Tao bao gia tu PO.
4. Doi PO dung muc Doi PO dong bo; khong doi trong form item. Nhap password, xac nhan.
5. Tao bao gia tu PO: chon gia PO hoac gia lich su khop ma + specs. Chi luu khi da xem ky gia.

AN TOAN:
- Yeu cau Supabase RPC crm_rename_customer_po da ton tai va quyen EXECUTE phu hop.
- Check trung tren API KHONG thay the rang buoc unique/kiem tra trong transaction SQL. RPC hien tai chi check db_customer_orders cung khach; chua dam bao atomic global uniqueness neu co ghi dong thoi.
- Chua chay build Next.js thanh cong (npm install bi treo); chua live test Vercel/Supabase.
- Chua hoan thanh kiem dinh tat ca tab; khong cam ket zero-conflict.
- Khong co SQL moi trong patch nay; file SQL quote archive trong goi la file tu ban patch truoc, khong can chay lai neu da chay.
