/** @type {import('next').NextConfig} */
// Upload chứng từ: Vercel giới hạn 4,5 MB/lần gửi -> cho server action nhận tới 4 MB (mặc định chỉ 1 MB).
module.exports = { reactStrictMode: true, experimental: { serverActions: { bodySizeLimit: "4mb" } } };
