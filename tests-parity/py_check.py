# Chiều ngược lại: Streamlit đọc bản web đã lưu -> plan_quote_save phải thấy "giống hệt" (không tạo -R thừa) và dòng web đúng cột.
import importlib.util, json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "web", "api"))
spec = importlib.util.spec_from_file_location("sq", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cases, web = json.load(open(sys.argv[2])), json.load(open(sys.argv[3])); bad = 0
for i, (c, w) in enumerate(zip(cases, web)):
    if any(r.get("__formula_error") for r in c["rows"]): continue
    got = m.plan_quote_save("Q", "ACME", c["recs"], [dict(r, quote_no="Q") for r in w])
    if list(got) != [None, "Q"]:
        bad += 1
        if bad < 10: print(f"✗ ca {i}: Streamlit lưu lại bản web không đổi -> {got}")
print(f"Streamlit đọc {len(web)} bản web: {'KHỚP 100%' if not bad else str(bad) + ' LỆCH'}"); sys.exit(1 if bad else 0)
