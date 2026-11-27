"""27/11 anh Alex – Báo giá: chống tái phát 3 lỗi (robot trình duyệt: tests-audit/e2e_bao_gia_ap_20261127/robot.js).
1) Gõ AP rồi =ap ở Giá bán, bấm REVIEW ra 0: ô vừa gõ phải ghi NGAY (không hoãn qua 2 lần chạy lại trang khi quá 60s) và
   đang mở Review thì vẽ lại cả trang. 2) Lưu báo giá xong Ở LẠI màn soạn (thấy XUẤT Excel). 3) Điện thoại thấy đủ 8 ô chi phí."""
import pathlib, re, unittest
Q = pathlib.Path("streamlit_tab_quote.py").read_text(encoding="utf-8")
CSS = pathlib.Path("erp_v4_style.py").read_text(encoding="utf-8")

def block(src, start, end):
    i = src.index(start); return src[i:src.index(end, i)]

class T(unittest.TestCase):
    def test_o_go_ghi_ngay_khong_hoan(self):
        cb = block(Q, "def on_grid_change():", "if st.__version__")
        self.assertIn("commit_grid_delta(", cb)
        self.assertNotIn("recovery_key", cb)            # không hoãn qua recovery (gây đổi key bảng 2 lần -> mất ô gõ)
        self.assertNotRegex(cb, r"\n\s*return\n")       # không thoát trước khi ghi
    def test_review_ve_lai_ca_trang(self):
        cb = block(Q, "def on_grid_change():", "if st.__version__")
        self.assertIn('"show_review"', cb)
        self.assertIn('st.session_state["_quote_grid_refresh"] = True', cb)
        frag = block(Q, "def render_quote_grid():", "st.data_editor(grid_base")
        self.assertIn('st.session_state.pop("_quote_grid_refresh", False)', frag)
    def test_luu_xong_o_lai_man_soan(self):
        save = block(Q, '"💾 LƯU LỊCH SỬ (QUAN TRỌNG)"', "except _QuoteUnchanged")
        self.assertNotIn('go("history")', save)
    def test_dien_thoai_khong_an_o_chi_phi(self):
        self.assertNotIn("[data-testid=stHorizontalBlock]:has(.q-zone-h){display:none", CSS)

if __name__ == "__main__": unittest.main()
