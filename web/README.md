# APL CRM – giao diện web 3D (React / Next.js)
Chạy SONG SONG với app Streamlit (không thay thế, không sửa dữ liệu). Đọc chung Supabase; khóa chỉ nằm ở máy chủ.

## Nối Vercel (1 lần, ~5 phút)
1. vercel.com → Sign up bằng GitHub → **Add New › Project** → chọn repo **APL-CRM**.
2. **Root Directory** = `web` (bấm Edit). Framework tự nhận Next.js.
3. **Environment Variables** (xem `.env.example`): `SUPABASE_URL`, `SUPABASE_KEY` (giống secrets.toml), `SESSION_SECRET` (chuỗi ngẫu nhiên ≥ 32 ký tự), `STREAMLIT_URL` (link app cũ).
4. **Deploy**. Mỗi lần merge vào main Vercel tự cập nhật.

## Chạy thử trên máy
`npm install` rồi `MOCK=1 npm run dev` (dữ liệu giả, đăng nhập demo / demo1234) hoặc tạo `.env.local` từ `.env.example` để dùng dữ liệu thật.

## Tiến độ
- Đợt 1: đăng nhập (tài khoản crm_users), khung 3D, Dashboard (chỉ xem). Trang chưa chuyển → mở app cũ (↗).
