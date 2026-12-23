"""ERP financial-invariance guard: staging must match the current production main branch.

Protects calculations and finance-reporting algorithms from accidental changes.
This does not replace parity or staging tests; it detects altered Python ASTs.
"""
from __future__ import annotations
import ast, hashlib, unittest
from pathlib import Path

LEGACY_ZIP_20261101_SHA256 = {
    'cost_overview_data': '108556af0135db79e665c12e6f892758a9da37c6b693575b88e9dc5c4e244dd6',
    'read_price_history': '33dc3887dbc8623493cc3cb25d041d0ea8fee22753d1b17e484975b1d9ca8057',
    'price_history_records': '43ccd7c3530eab86424334bf892994d9e6f35653743f6660007177302e82e2d8',
    'price_history_index': '6e7e6482b0d25dc6d1917ee2676775a548434c7adb8b91890081ad3096462f55',
    'find_old_price': 'a03a7483973c1af931a9f3e82362dacbf5f9cf883d20b61dd07fd5deb07d28ec',
    'vat_opt': '7154f5ad48bc8c634acce8532af52cfd4518151c71862378e21daa3d1d027380',
    'payment_due_date': 'f4657a960f5d95c5195553e5d3335d6559270ef6b7712db403f32f834f16794c',
    'calc_eta': '2450e1ca7769df3c34724ae1c0742114da97250001b1ee627dad620ecdcc0691',
    'kho_price': 'd07d20db4c66632cbb2a134bc2a98ce7c9646d93fab709a9cfa3c5fee6c8bbe1',
    'quote_formula_deps': '8bd3f00373682c7a662e103620fbc8d15ac6cc31a63a646842fd15136e2da886',
    'quote_formula_values': '6ac4041e346488addd496862c9637d812de0f9984d1afede39182f55fee7007c',
    'quote_restore_costs': 'fe33361e04e14917b5526fecee273adf6bf34490eaa0f999dc7a3008101928e1',
    'quote_low_margin_rows': '390c733bbe763cd29128e32f0ff768abfa73c29ce1f27d2f2b33788e17cb1aae',
    'quote_calculate': '1a561f3a3b419f2ef617d90523be4b5fb22c844c73d0466bbc4900a96aa06fb3',
    'estimate_after_tax': 'eed88937c912e17b8f75e72193eed7db40eeeb63697b2747bc65009d6c75143f',
    'is_cell_formula': '8526818898e4c3c77eff9f52705cccb971a8bba90db961a0bf89f591ea7074f1',
    'eval_cell_formula': '8b5b5da6874200e5cd6668aebba4bc6bdd7b78b1a52b1d8943ee6da8437fa0be',
    'parse_formula': 'ff2f1d96cf7c8a566199f9ed7b1f7a20aa4af5f034e2c137bf53a7a7346fa7a8',
    'supplier_pay_plan': '088aa4738be48dd26712a75ea779f728de2878639020ea668757ceb2a9f44fb9',
    'supplier_po_totals': '8b3610a8a256e4fa28847fa1820f71d5e7e34e26b2a479724c712ca7ea7a0b41',
    'po_profit_actual': '876b1ab0028b6a613d77abd40c3d2360d6529059f8a64c7735a01bbdf404ed99',
    'report_data': 'b7f55b9d5c4f9d40ab1d829a5ccb756b99aa591848cc3706f00daaa5320f05e6',
    'receivable_aging': '55e53c262c8c84a95afcb933145798aeedca85f38237ede83f82ea2696714648',
 }


# Exact hashes of 23 financial functions currently in main (verified staging parity).
CURRENT_MAIN_20261102_SHA256 = {
    'cost_overview_data': '1b1631f43c69bd00ec8efa3ed17f87e57da83e988b5407c1ce9dc7a6c9ebdb1d',
    'read_price_history': 'cbdbfe0dbad84651675e9e3b7dfe8b1afedaae9a47df067e19d26b7bf00cee12',
    'price_history_records': '1b957e0392027241eef0993f0bc236d9702a4d8c4b618a7413b4502c40fc50c5',
    'price_history_index': '32022aade4029bf81841bfc6e0dddef571543904ce40f12a961c47c842de9438',
    'find_old_price': '14476dd441e544c3c9f5f0c267cca315c9d2456f00067ffa7ef35b086ae49d8c',
    'vat_opt': 'bdfb9c4d4edd375b8782f03efb8201f7fee3b2e08007050efa92c576cad09fec',
    'payment_due_date': '62ce639c85495a67291a31ea1704ab11db4cd2e6b223e61f1b2cd44cd006d706',
    'calc_eta': '3277c0015e8597a6994cc0392daa6b68fe9d70b0f0d570c3c6b49faa73abf4a4',
    'kho_price': 'b9b41b1396f2a4ada556ef7c61cbb5e46a00057dd2f675373fab4aa0e311cd49',
    'quote_formula_deps': '02cdf685cbfffa3519ec750f594401a99bfb0744b907611a3f7fbc989a0bf7d0',
    'quote_formula_values': '903be25615935ac60ca5c958ad0397a2a5ae61d632e5a7e27eb801c7861a9ed9',
    'quote_restore_costs': 'a1bf808c3bf655ec524eeb62a1da9fb18bc5fedb032064b81446c343106bc01c',
    'quote_low_margin_rows': '9b9b6de6723f7e291de353d0cf22bac396db7646e6e66d8374c2e5fc7329ac3f',
    'quote_calculate': 'd4377a524b1505d269317cdd897a6b77f8afc32c6e628d6d49d31fa1156aa6f7',
    'estimate_after_tax': '2eb415ae3b2ee215a3c7c58761321007138e2def48e60e0c823cb13380a75681',
    'is_cell_formula': '294ccc02089934636630fb5ef8a381ea10d2042189cb432c3770c7ea5714f2ad',
    'eval_cell_formula': '40034a8ca50752bb4d877dceeea5a85c636ddde9b2ea141e68d2269f01886a75',
    'parse_formula': 'fb2b2cd815f5bb8a37ba7f526f83da1c1374dae27160e772c9b98eb5618cb991',
    'supplier_pay_plan': 'abf9c359a7277c6c4cb70da93dfa76fab844020e3cdd20525d3df1ef0de51f13',
    'supplier_po_totals': 'ce2590d53a03c25d5712218fc719bbc91bd934c913a22544d3c44b1efd7e2e35',
    'po_profit_actual': '6f10b80faa5cf2945310d60a40fbcd3cc8e2507d51631d4f988b3791623d6646',
    'report_data': 'ab5614ce99699c4f7a14034ce2bbc1e213a6596d06cadf50125cef21aab7b507',
    'receivable_aging': '9d3359e6c4941906c2979c13209c616be60f1f3ed73b80aea3b0a103a3648d00',
}

# Hash = sha256(ast.unparse(hàm)) – KHÔNG phụ thuộc phiên bản Python (ast.dump khác giữa Python 3.11 của CI và 3.13 máy dev).
# Thay đổi CÓ CHỦ ĐÍCH trên staging (kiểm toán 06/11/2026, có test tái hiện trong tests-audit/). Mọi thay đổi khác vẫn bị chặn.
APPROVED_STAGING_CHANGES = {
    'price_history_index': ('fc234cb8b6fe049b23a0c3a44c0de16df3dedcb41366c3c97d5047fd3ef7f84b', '23/12 anh Alex: hàng Original và hàng Copy cùng thông số không lẫn giá – khóa tra giá đã báo thêm nhãn; dòng không nhãn giữ nguyên kết quả (tests/test_original_copy.py)'),
    'find_old_price': ('fdb522a6e5122a19ee6d13b53ee8db119918a49f21565be615373aca6b84b248', '23/12 anh Alex: hàng Original và hàng Copy cùng thông số không lẫn giá – khóa tra giá đã báo thêm nhãn; dòng không nhãn giữ nguyên kết quả (tests/test_original_copy.py)'),
    'quote_calculate': ('f98c4d0568f956f7a02c491ebe3339c8bb67bc21967ed55c4f7e69eaa4223f74', '17/11 anh Alex CÔNG THỨC NET PROFIT: Thuế NK/VAT theo giá khai D = P(1−M)/(1+T) (quote_import_cost, tests/test_net_profit_cong_thuc.py); 17/11 anh Alex: bật Nego -> thành tiền/GAP/lãi theo giá SAU Nego (quote_sell_price); tắt = như cũ (tests/test_vat_nego.py, tests-audit/e2e_vat_nego) Thuế TNDN sửa chữa theo lãi sau chi phí hoặc tổng thanh toán, với tỷ lệ nhập trong báo giá. Hàng G: thay riêng chi phí mua theo dòng, giữ giá kho, có ca 0/10.000 và tắt trong tests/test_net_profit_cong_thuc.py.'),
    'quote_restore_costs': ('bb3b5d270121706b20370ef2e925f39b9ce5a77c886932b5560f62a06126a2eb', '17/11 nạp lại ô M (Lãi khai HQ %) + R (VAT khấu trừ %); 17/11 mở lại báo giá đã lưu: bật lại nút gạt VAT/Nego/Remark của chính báo giá đó (tests-audit/e2e_vat_nego); 18/11 + nút gạt Image (tests-audit/e2e_image_bao_gia) Khôi phục lựa chọn hóa đơn đầu vào khi mở lại báo giá hoặc bản nháp. Khôi phục lựa chọn hiển thị giá target trên staging.'),
    'supplier_po_totals': ('d4a8f7e0bcde14e8b3adbab028aa002be8839624d572c39773661e32b7d0e309', '07/11 tự test chuỗi đầy đủ: PO NCC nhiều dòng -> ETA = dòng xa nhất (như Tracking), đợt còn lại không đến hạn sớm (tests-audit/test_i_row_pick_search.py SP02)'),
    'report_data': ('7c9b3ff8305aacc71d43df89de4383787ab063cbda85580b2b69bb489ae94f04', '15/11 anh Alex duyệt sửa: biến "a" che ngày đầu kỳ → Báo cáo quản trị văng TypeError khi có tiền thu (e2e tests-audit/e2e_sap_xep_workflow); 15/11 anh Alex: Đã thu tính cả phiếu thu nhiều lần (erp_cost_match.collections, test tests/test_cost_match.py + e2e tests-audit/e2e_thuc_chi); B3 06/11: truyền dòng tờ khai vào po_profit_actual; 14/11: sổ chi phí đọc qua company_expenses() (1 lần/lần chạy, cùng dữ liệu)'),
    'eval_cell_formula': ('9a6e847afb17083e7956de9a9757192b664def683a9be152cc8efa492e3a7efd', 'AUD-P2-05: công thức lỗi/chia 0 trả None (báo lỗi) thay vì 0 âm thầm'),
    'po_profit_actual': ('1ad0e5905162e67cb1bee09b5838abb26882762b0d21a426ef451b238432a281', '16/11 Dashboard −90%: item full_data lặp giữa các dòng cùng PO chỉ tính 1 lần (erp_customs_profit.po_items, tests/test_hq_dedupe_full_data.py); AUD-P1-01/02 + B3/B4 06/11: số thực lấy từ item_landed_cost (thuế/cước theo dòng tờ khai khi đã nối; PO NCC chưa có lịch trả dùng giá trị PO NCC)'),
    'receivable_aging': ('37918334ec6d78fc4dc1c8f8104271cbed6582a199118e744bb5fff79f191048', 'AUD-P2-08: HĐ chưa có hạn TT vẫn tính vào tổng nợ (cột riêng)'),
    'supplier_pay_plan': ('6242b517473103b6261dc58dbb602df760e270147287b2e514613c70a5a5edba', 'AUD-P2 SP09 (anh Alex 06/11): điều khoản NCC >100% báo lỗi, không tự đổi thành trả 100% ngay; 08/11 dữ liệu thật: "45 working days" cộng ngày làm việc, không coi là trả ngay (tests-audit/test_j_real_data_fixes.py)'),
    'estimate_after_tax': ('6b2f8207e03d389bf7b2ad284ec0e2a3f1d17f95c5dc68e4580ac25518ba7b87', 'Tóm tắt thuế đã trừ một lần và cơ sở tính tương ứng lựa chọn hóa đơn.'),
}

class FinancialIntegrityTests(unittest.TestCase):
    def test_current_main_financial_functions_ast_unchanged(self):
        source = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf8")
        actual = {n.name: hashlib.sha256(ast.dump(n, include_attributes=False).encode()).hexdigest()
                  for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
        # The historical ZIP hashes were generated under a different Python AST
        # version. FunctionDef serialization changes across Python versions, so
        # those digests cannot safely gate a Python 3.11 build.
        # The current production main branch is the authoritative unmodified
        # baseline for a staging-only ERP-V2 release.
        import subprocess
        root = Path(__file__).resolve().parents[1]
        if subprocess.run(["git", "rev-parse", "-q", "--verify", "origin/main"], cwd=root,
                          capture_output=True).returncode:  # 27/11: clone 1 nhánh thiếu origin/main
            subprocess.run(["git", "fetch", "-q", "--depth=1", "origin", "main:refs/remotes/origin/main"],
                           cwd=root, capture_output=True)
        baseline_source = subprocess.check_output(
            ["git", "show", "origin/main:streamlit_app.py"], cwd=Path(__file__).resolve().parents[1],
            text=True, encoding="utf-8")
        baseline = {n.name: hashlib.sha256(ast.dump(n, include_attributes=False).encode()).hexdigest()
                    for n in ast.parse(baseline_source).body if isinstance(n, ast.FunctionDef)}
        approved_src = {n.name: hashlib.sha256(ast.unparse(n).encode()).hexdigest()
                        for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
        for name in LEGACY_ZIP_20261101_SHA256:
            with self.subTest(name=name):
                self.assertIn(name, baseline, f"Missing production financial function: {name}")
                approved = APPROVED_STAGING_CHANGES.get(name, (None, ""))[0]
                if approved_src.get(name) != approved:
                    self.assertEqual(actual.get(name), baseline[name],
                                     f"Staging changed production financial logic: {name}")

if __name__ == "__main__": unittest.main()
