"""16/11 anh Alex: Gợi ý mã HS + thuế NK cho 1 mặt hàng (Tracking › Giao nhận › Hải quan).
Ưu tiên lịch sử trong DB (đã lưu theo mã hàng → tờ khai ECUS thật → IMPORT DATA), chỉ hỏi Gemini khi bấm nút.
AI chưa chắc → hỏi lại (chất liệu, công dụng…) → người dùng trả lời → hỏi tiếp. Người dùng xác nhận rồi mới lưu vào
bảng gốc crm_customs_names (theo mã hàng, cùng chỗ English name for customs) → mọi tab đọc chung.
Gửi Gemini CHỈ tên/mô tả kỹ thuật hàng + câu trả lời + mã HS ứng viên; KHÔNG gửi khách, PO, giá."""
from __future__ import annotations
import json, re, unicodedata
import streamlit as st

HS_FIELDS = ("hs_code", "import_tax_pct", "hs_note")
MAX_TXT = 400


def fold(s):
    s = unicodedata.normalize("NFD", str(s or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def _words(s):
    return {w for w in re.findall(r"[a-z0-9]+", fold(s)) if len(w) > 2 or w.isdigit()}


def hs_clean(v):
    """'8501.10-90' → '85011090'; chỉ giữ số, 4–10 chữ số, không hợp lệ → ''."""
    d = re.sub(r"\D", "", str(v or ""))
    return d if 4 <= len(d) <= 10 else ""


def pct(v):
    try:
        x = float(str(v).replace("%", "").replace(",", ".").strip())
        return x if 0 <= x <= 100 else None
    except Exception: return None


def candidates(text, saved=None, decl_lines=(), lib=(), k=5):
    """Ứng viên HS từ dữ liệu đã có, xếp: đã lưu theo mã hàng > tờ khai thật > IMPORT DATA (theo độ trùng từ).
    -> [{hs_code, tax_pct, desc, src, score}] (mỗi HS 1 dòng)."""
    q = _words(text); out = []
    if saved and hs_clean(saved.get("hs_code")):
        out.append({"hs_code": hs_clean(saved["hs_code"]), "tax_pct": pct(saved.get("import_tax_pct")), "desc": saved.get("hs_note") or "",
                    "src": "Đã lưu cho mã hàng này", "score": 99.0})
    for src, rows, dk, tk in (("Tờ khai ECUS đã khai", decl_lines, ("description",), "import_tax_rate"),
                              ("IMPORT DATA (Master data)", lib, ("clearance_custom_info", "name_in_forwarder"), "import_tax_percent")):
        for r in rows or ():
            hs = hs_clean(r.get("hs_code") or r.get("hscode"))
            if not hs or not q: continue
            d = " ".join(str(r.get(c) or "") for c in dk)
            w = _words(d)
            hit = len(q & w)
            if not hit: continue
            sc = hit / len(q) + (0.2 if src.startswith("Tờ khai") else 0)
            if sc >= 0.3: out.append({"hs_code": hs, "tax_pct": pct(r.get(tk)), "desc": d.strip()[:160], "src": src, "score": round(sc, 3)})
    best = {}
    for c in sorted(out, key=lambda c: -c["score"]):
        best.setdefault(c["hs_code"], c)
    return list(best.values())[:k]


PROMPT = ("Bạn là chuyên gia phân loại hàng hoá hải quan Việt Nam (Biểu thuế XNK, AHTN 8 số). Dựa vào mô tả hàng, trả về MỘT JSON duy nhất:\n"
          '{"hs_code":"8 số","tax_pct":số % thuế NK ưu đãi (MFN) hoặc null,"tax_form_e_pct":số % thuế ACFTA (C/O form E, hàng Trung Quốc) hoặc null,'
          '"confidence":"cao"|"trung bình"|"thấp","reason":"1-3 câu tiếng Việt: chương/nhóm và lý do","questions":["câu hỏi"]}\n'
          "Nếu thiếu thông tin quyết định mã (chất liệu, công dụng, nguyên lý, công suất/điện áp, có động cơ không, dùng cho máy gì…) thì "
          "đặt confidence thấp/trung bình và hỏi tối đa 3 câu NGẮN, cụ thể trong questions; đủ rồi thì questions = []. "
          "Ưu tiên mã ứng viên đã khai trước đây nếu đúng bản chất hàng. Không bịa: chưa chắc thuế thì để null.")


def build_body(item, answers=(), cands=()):
    """Nội dung gửi Gemini: chỉ mô tả hàng + Q/A + HS ứng viên (không có khách/PO/giá)."""
    lines = [f"{k}: {str(v)[:MAX_TXT]}" for k, v in (("Tên hàng", item.get("name")), ("English name", item.get("en")),
                                                    ("Thông số / mô tả", item.get("specs")), ("Hãng / model", item.get("brand")),
                                                    ("Xuất xứ", item.get("origin"))) if str(v or "").strip()]
    if answers: lines += ["", "Người dùng đã trả lời:"] + [f"- {q[:200]} → {a[:MAX_TXT]}" for q, a in answers if str(a).strip()]
    if cands: lines += ["", "Mã HS ứng viên từ dữ liệu đã khai:"] + [f"- {c['hs_code']} ({c['src']}): {c['desc'][:120]}" for c in cands]
    return {"system_instruction": {"parts": [{"text": PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": "\n".join(lines)}]}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1024, "responseMimeType": "application/json"}}


def parse(txt):
    """Chữ Gemini → dict chuẩn; JSON hỏng → lỗi."""
    m = re.search(r"\{.*\}", str(txt or ""), re.S)
    if not m: raise RuntimeError("Gemini không trả JSON")
    d = json.loads(m[0])
    qs = [str(q).strip() for q in (d.get("questions") or []) if str(q).strip()][:3]
    return {"hs_code": hs_clean(d.get("hs_code")), "tax_pct": pct(d.get("tax_pct")), "tax_form_e_pct": pct(d.get("tax_form_e_pct")),
            "confidence": str(d.get("confidence") or "").strip(), "reason": str(d.get("reason") or "").strip()[:600], "questions": qs}


@st.cache_data(show_spinner=False, ttl=30 * 86400, max_entries=500)
def _ask_cached(body_json, _key, model=""):
    import erp_help_ai as A
    body = json.loads(body_json)
    for m in ([model] if model else []) + list(A.MODELS):
        txt = A._post(_key, m, body, 30)
        if txt is not None: return parse(txt)
    raise RuntimeError("Không có model Gemini nào dùng được")


def ask(item, answers=(), cands=()):
    """-> (kết quả | None, lý do lỗi). Hỏi y hệt lần trước dùng lại cache (không gọi API)."""
    import erp_help_ai as A
    key = A._secret("GEMINI_API_KEY")
    if not key: return None, "chưa thấy GEMINI_API_KEY trong Secrets"
    try: return _ask_cached(json.dumps(build_body(item, answers, cands), ensure_ascii=False, sort_keys=True), key, A._secret("GEMINI_MODEL")), ""
    except Exception as e: return None, A.why(e) if str(e)[:3].isdigit() else str(e)[:160]


def save(upsert, key, code, name, hs, tax, note, actor, customs_name=""):
    """Ghi HS + thuế vào bảng gốc theo mã hàng (giữ English name / Tên VAT). Thiếu cột (SQL chưa chạy) → báo rõ."""
    hs = hs_clean(hs)
    if not key: raise ValueError("Thiếu mã hàng / tên hàng")
    if not hs: raise ValueError("Mã HS phải có 4–10 chữ số")
    from datetime import datetime, timezone
    rec = {"item_key": key, "item_code": str(code or ""), "item_name": str(name or "")[:300], "hs_code": hs,
           "import_tax_pct": pct(tax), "hs_note": str(note or "").strip()[:500], "updated_by": actor,
           "updated_at": datetime.now(timezone.utc).isoformat()}
    if str(customs_name or "").strip(): rec["customs_name"] = str(customs_name).strip()[:500]   # tên khai HQ cùng bảng gốc
    try: upsert(rec)
    except Exception as e:
        if "hs_code" in str(e) or "import_tax_pct" in str(e) or "hs_note" in str(e):
            raise RuntimeError("Chưa chạy SQL sql/20261116_customs_hs.sql (thêm cột HS vào crm_customs_names)") from e
        raise
    return rec


def _items(sources):
    """Danh sách mặt hàng (mã · tên) từ PO NCC, không trùng."""
    seen = {}
    for s in sources or ():
        code, name = str(s.get("item_code") or "").strip(), str(s.get("item_name") or "").strip()
        if not (code or name): continue
        k = fold(code) or "n:" + fold(name)
        seen.setdefault(k, {"code": code, "name": name, "specs": str(s.get("specs") or "")[:MAX_TXT],
                            "brand": " ".join(str(s.get(c) or "") for c in ("brand", "model")).strip()})
    return seen


def render(st, sources, fetch_rows, names, key_of, upsert, actor="unknown"):
    """Compact item lookup; reveal confirmation only on explicit action."""
    items = _items(sources)
    lab = {k: " · ".join(dict.fromkeys(x for x in (v["code"], v["name"][:60]) if x)) for k, v in items.items()}
    pick = st.selectbox("Mặt hàng", sorted(items, key=lab.get), index=None, format_func=lambda k: lab.get(k, k), key="hs_item",
                        accept_new_options=True, placeholder="Gõ mã hàng / tên hàng (chọn từ PO NCC hoặc gõ hàng mới)…",
                        label_visibility="collapsed")
    if not pick:
        st.caption("Bước tiếp: chọn mặt hàng ▸ xem mã HS đã khai trước đây ▸ ✨ Hỏi AI nếu chưa có ▸ trả lời câu hỏi (nếu có) ▸ 💾 Lưu cho mã hàng.");return
    it = items.get(pick) or {"code": "", "name": pick, "specs": "", "brand": ""}
    ikey = key_of(it["code"], it["name"]); saved = names().get(ikey) or {}
    details_key=f"hs_details_{ikey}"
    data_key=f"hs_details_data_{ikey}"
    en,origin,specs=st.session_state.get(data_key,(saved.get("customs_name", ""),"China",it["specs"]))
    if st.button("Ẩn thông số" if st.session_state.get(details_key) else "Thông số kỹ thuật & xuất xứ",key=f"hs_details_toggle_{ikey}"):
        st.session_state[details_key]=not st.session_state.get(details_key,False)
    if st.session_state.get(details_key):
        c1, c2 = st.columns(2)
        en = c1.text_input("Tên khai hải quan (tiếng Anh)", en, key=f"hs_en_{ikey}")
        origin = c2.text_input("Xuất xứ", origin, key=f"hs_origin_{ikey}")
        specs = st.text_area("Thông số / mô tả (chất liệu, công dụng, điện áp…)", specs, key=f"hs_specs_{ikey}", height=80)
        st.session_state[data_key]=(en,origin,specs)
    text = " ".join((it["code"], it["name"], en, specs))
    try: cands = candidates(text, saved, fetch_rows("crm_customs_lines"), fetch_rows("crm_import_data"))
    except Exception: cands = candidates(text, saved)
    from erp_hs_matching import conflicting_use
    cands=[c for c in cands if not conflicting_use(text,c['desc'])]
    if cands and not st.session_state.get('hs_match_result'):
        c = cands[0]
        rate = "Chưa rõ" if c["tax_pct"] is None else f"{c['tax_pct']:g}%"
        st.caption(f"HS {c['hs_code']} · Thuế {rate} · {c['src']} (tham khảo)")
        with st.expander("Lịch sử & nguồn đối chiếu", expanded=False):
            st.dataframe([{"Mã HS": c["hs_code"], "Thuế NK %": c["tax_pct"], "Nguồn": c["src"], "Mô tả đã khai": c["desc"]} for c in cands], hide_index=True, width="stretch")
    elif not st.session_state.get('hs_match_result'): st.caption("Chưa có mã HS lịch sử phù hợp.")
    from erp_hs_matching import render as render_matching
    edit_key = f"hs_edit_{ikey}"
    if st.session_state.get("hs_match_result"):
        st.session_state.pop(edit_key, None)
    old_result=st.session_state.get('hs_match_result')
    selection = render_matching(st, fetch_rows, it, saved, en, specs, origin)
    if st.session_state.get('hs_match_result') is not old_result and st.session_state.get('hs_match_result'):
        st.session_state[details_key]=False
        st.rerun()
    if selection:
        st.session_state[edit_key] = True
    if not st.session_state.get(edit_key):
        if st.button("Nhập / sửa thủ công", key=f"hs_manual_{ikey}"):
            st.session_state[edit_key] = True
            # 20/11: còn kết quả tra cứu thì lượt sau bỏ chế độ sửa -> gõ 1 ký tự là mất ô nhập; nhập tay = ẩn kết quả
            for k in ("hs_match_result", "hs_match_web_results"): st.session_state.pop(k, None)
            st.rerun()
        else:
            return
    if st.button("Đóng xác nhận", key=f"hs_close_{ikey}"):
        st.session_state.pop(edit_key, None)
        st.session_state.pop("hs_match_selection", None)
        st.rerun()
    top = selection or default(saved, None, [])
    st.caption("Chọn mã HS và mức thuế đã kiểm tra, hoặc nhập tay. Chỉ ghi khi bấm Lưu.")
    f1, f2, f3 = st.columns([1, 1, 2]); v = abs(hash((top["hs_code"], top["tax_pct"], top["note"])))   # gợi ý mới → ô điền lại theo gợi ý mới
    hs = f1.text_input("Mã HS ✎", top["hs_code"], key=f"hs_code_{ikey}_{v}")
    tax = f2.number_input("Thuế NK % ✎", 0.0, 100.0, float(top["tax_pct"]) if top["tax_pct"] is not None else None, 0.5, key=f"hs_tax_{ikey}_{v}", format="%g")
    note = f3.text_input("Ghi chú", top["note"], key=f"hs_note_{ikey}_{v}")
    if st.button("💾 Lưu cho mã hàng", key=f"hs_save_{ikey}", type="primary", disabled=not hs_clean(hs) or tax is None):
        try:
            save(upsert, ikey, it["code"], it["name"], hs, tax, note, actor, en)
            for k in (edit_key, "hs_match_selection", "hs_match_result", "hs_match_web_results"):
                st.session_state.pop(k, None)
            st.toast(f"Đã lưu HS {hs_clean(hs)} · thuế {tax:g}% cho {it['code'] or it['name']}"); st.rerun()
        except Exception as e: st.error("Không lưu được: " + str(e)[:200])


def default(saved, res, cands):
    """Số điền sẵn: đã lưu theo mã hàng > AI (đã xét mã cũ) > mã đã khai giống nhất."""
    if saved and hs_clean(saved.get("hs_code")) and not res:
        return {"hs_code": hs_clean(saved["hs_code"]), "tax_pct": pct(saved.get("import_tax_pct")), "note": saved.get("hs_note") or ""}
    if res and res.get("hs_code"): return {"hs_code": res["hs_code"], "tax_pct": res.get("tax_pct"), "note": res.get("reason", "")[:200]}
    c = (cands or [{}])[0]
    return {"hs_code": c.get("hs_code", ""), "tax_pct": c.get("tax_pct"), "note": ""}


