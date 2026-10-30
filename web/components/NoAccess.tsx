export default function NoAccess({ page }: { page: string }) {
  return <div className="glass mt-6 p-6 text-sub">Vai trò của bạn không được xem trang <b className="text-ink">{page}</b>.</div>;
}
