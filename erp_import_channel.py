"""17/11 anh Alex: Tư vấn kênh nhập khẩu cho PO khách (SH / OZ / DHL).
SH, OZ: phí ủy thác theo bậc giá trị 1 pcs + cước theo kg (hoặc m3), thuế NK ≈ 0. DHL: cước + thuế NK theo mã HS.
Gợi ý kênh rẻ nhất + lý do, cảnh báo LỖ / biên thấp (đơn 3-4 triệu đi DHL dễ lỗ). Bấm Đồng ý → điền cột "Khai báo" cả PO.
Bảng phí lưu crm_settings (key import_channel_cfg, sửa được); cân nặng 1 pcs lưu crm_settings (key item_weights) theo mã hàng;
mã HS + thuế NK đọc bảng gốc crm_customs_names (Gợi ý HS) → lịch sử tờ khai/IMPORT DATA → AI (chỉ khi bấm)."""
from __future__ import annotations
import json, re
import streamlit as st

CFG_KEY, W_KEY = "import_channel_cfg", "item_weights"
CHANNELS = ("SH", "OZ", "DHL")
# bậc: trị giá 1 pcs tới (VND), SH = base + var × n, OZ = (base + var) × n  (vd bậc 25-100tr, 2 pcs: SH 600k, OZ 1.200k)
DEFAULT_TIERS = [(10e6, 500e3, 0, 500e3, 10e3), (25e6, 500e3, 0, 500e3, 25e3), (100e6, 200e3, 200e3, 500e3, 100e3),
                 (200e6, 200e3, 400e3, 500e3, 200e3), (300e6, 200e3, 450e3, 500e3, 300e3), (400e6, 200e3, 600e3, 500e3, 400e3),
                 (500e6, 200e3, 750e3, 500e3, 500e3), (600e6, 200e3, 600e3, 500e3, 600e3), (700e6, 200e3, 700e3, 500e3, 700e3)]
TIER_COLS = ("Trị giá 1 pcs tới (VND)", "SH phí cố định", "SH phí / pcs", "OZ phí cố định", "OZ phí / pcs")
DEFAULT_CFG = {"tiers": [list(t) for t in DEFAULT_TIERS], "count_by": "pcs",
               "SH_kg": 15000, "OZ_kg": 30000, "SH_m3": 2_000_000, "OZ_m3": 2_500_000, "SH_tax": 0.0, "OZ_tax": 0.0,
               "DHL_kg": 250_000, "DHL_min_kg": 1.0, "DHL_fee": 300_000, "DHL_tax_unknown": 10.0, "low_margin": 10.0}
NUM_FIELDS = [("SH_kg", "SH cước / kg"), ("OZ_kg", "OZ cước / kg"), ("SH_m3", "SH cước / m3 (hàng to)"), ("OZ_m3", "OZ cước / m3 (hàng to)"),
              ("DHL_kg", "DHL cước / kg (ước tính)"), ("DHL_min_kg", "DHL kg tối thiểu"), ("DHL_fee", "DHL phí thông quan / đơn"),
              ("DHL_tax_unknown", "Thuế NK % tạm khi chưa có HS"), ("SH_tax", "SH thuế NK %"), ("OZ_tax", "OZ thuế NK %"),
              ("low_margin", "Cảnh báo khi biên lãi < %")]


def num(v, d=0.0):
    try:
        x = float(str(v).replace(",", "").replace("%", "").strip())
        return x if x == x else d
    except Exception: return d


def cfg_from(raw):
    """JSON trong crm_settings → cấu hình đủ khoá (thiếu/hỏng → mặc định)."""
    try: d = json.loads(raw) if isinstance(raw, str) else dict(raw or {})
    except (TypeError, ValueError): d = {}
    c = {**DEFAULT_CFG, **{k: v for k, v in d.items() if k in DEFAULT_CFG}}
    t = [[num(x) for x in r][:5] for r in c["tiers"] if isinstance(r, (list, tuple)) and len(r) >= 5 and num(r[0]) > 0]
    c["tiers"] = sorted(t, key=lambda r: r[0]) or [list(x) for x in DEFAULT_TIERS]
    return c


def tier(cfg, unit_value):
    """Bậc theo trị giá 1 pcs → (bậc, vượt bảng?)."""
    for t in cfg["tiers"]:
        if unit_value <= t[0]: return t, False
    return cfg["tiers"][-1], True


def trust_fee(cfg, lines, ch):
    """Phí ủy thác cả PO. SH: phí cố định (bậc cao nhất) + Σ phí/pcs × n; OZ: Σ (cố định + phí/pcs) × n (nhiều item OZ đắt lên nhanh)."""
    if not lines: return 0.0
    fee, base = 0.0, 0.0
    for ln in lines:
        t, _ = tier(cfg, ln["unit"]); n = max(1.0, ln["qty"]) if cfg["count_by"] == "pcs" else 1.0
        if ch == "SH": base = max(base, t[1]); fee += t[2] * n
        else: fee += (t[3] + t[4]) * n
    return fee + base


def compare(cfg, lines, m3=0.0, profit_base=None, revenue=0.0):
    """Tổng chi phí từng kênh. lines: [{name, qty, unit (giá mua VND/pcs), value (giá mua cả dòng), kg (1 pcs|None), tax (HS %|None)}].
    profit_base = lãi PO CHƯA trừ thuế NK + vận chuyển (tránh trừ 2 lần). -> (list kênh rẻ→đắt, thiếu {kg: [...], hs: [...]})."""
    kg_miss = [ln["name"] for ln in lines if not ln.get("kg")]
    hs_miss = [ln["name"] for ln in lines if ln.get("tax") is None]
    kg = sum((ln.get("kg") or 0) * max(1.0, ln["qty"]) for ln in lines)
    over = any(tier(cfg, ln["unit"])[1] for ln in lines)
    out = []
    for ch in CHANNELS:
        if ch == "DHL":
            fee = cfg["DHL_fee"]; ship = max(kg, cfg["DHL_min_kg"]) * cfg["DHL_kg"]
            tax = sum(ln["value"] * (cfg["DHL_tax_unknown"] if ln.get("tax") is None else ln["tax"]) / 100 for ln in lines)
        else:
            fee = trust_fee(cfg, lines, ch)
            ship = m3 * cfg[f"{ch}_m3"] if m3 > 0 else kg * cfg[f"{ch}_kg"]
            tax = sum(ln["value"] for ln in lines) * cfg[f"{ch}_tax"] / 100
        tot = fee + ship + tax
        o = {"ch": ch, "fee": fee, "ship": ship, "tax": tax, "total": tot, "profit": None, "margin": None}
        if profit_base is not None:
            o["profit"] = profit_base - tot; o["margin"] = o["profit"] / revenue * 100 if revenue else None
        out.append(o)
    out.sort(key=lambda o: o["total"])
    return out, {"kg": kg_miss, "hs": hs_miss, "over": over}


def vnd(x): return f"{x:,.0f}"


def flag(cfg, o):
    if o["profit"] is None: return ""
    if o["profit"] < 0: return "🔴 LỖ"
    if o["margin"] is not None and o["margin"] < cfg["low_margin"]: return f"⚠️ biên < {cfg['low_margin']:g}%"
    return "✅"


def advise(cfg, opts, miss, *, include_warnings=True):
    """-> (kênh gợi ý, lý do 1-3 câu)."""
    best, nxt = opts[0], opts[1] if len(opts) > 1 else None
    why = [f"**{best['ch']}** rẻ nhất: {vnd(best['total'])}đ (phí {vnd(best['fee'])} + cước {vnd(best['ship'])} + thuế NK {vnd(best['tax'])})"
           + (f", rẻ hơn {nxt['ch']} {vnd(nxt['total'] - best['total'])}đ." if nxt else ".")]
    dhl = next(o for o in opts if o["ch"] == "DHL")
    if best["ch"] != "DHL" and dhl["tax"] > 0 and (include_warnings or not miss["hs"]):
        why.append(f"DHL phải nộp thuế NK ≈ {vnd(dhl['tax'])}đ theo mã HS.")
    if not include_warnings:
        return best["ch"], " ".join(why)
    if best["profit"] is not None:
        if best["profit"] < 0: why.append(f"🔴 Kể cả kênh rẻ nhất PO vẫn LỖ {vnd(-best['profit'])}đ – xem lại giá bán / gộp đơn.")
        elif best["margin"] is not None and best["margin"] < cfg["low_margin"]: why.append(f"⚠️ Biên lãi còn {best['margin']:.1f}%.")
        bad = [o["ch"] for o in opts if o["profit"] is not None and o["profit"] < 0]
        if bad and best["profit"] >= 0: why.append(f"🔴 Đi {', '.join(bad)} là LỖ.")
    if miss["kg"]: why.append(f"Chưa có cân nặng {len(miss['kg'])} mặt hàng → cước tính 0, bấm ✨ Tìm cân nặng & HS hoặc nhập tay.")
    if miss["hs"]: why.append(f"{len(miss['hs'])} mặt hàng chưa có mã HS → DHL tạm tính thuế {cfg['DHL_tax_unknown']:g}%.")
    if miss["over"]: why.append("Có hàng > bậc cuối bảng phí → tạm dùng bậc cuối, hỏi lại SH/OZ.")
    return best["ch"], " ".join(why)


# ---------- AI: cân nặng + HS theo part number (Gemini + Google Search, chỉ khi bấm, cache 30 ngày) ----------
PROMPT = ("Bạn là chuyên viên mua hàng/nhập khẩu. Với từng mặt hàng (part number, tên, thông số, hãng) hãy tra trên internet "
          "(datasheet, trang hãng, shop) và trả về DUY NHẤT 1 mảng JSON: "
          '[{"i":số thứ tự,"kg":cân nặng 1 pcs đã đóng gói (kg, số) hoặc null,"hs_code":"8 số AHTN VN" hoặc "",'
          '"tax_pct":thuế NK ưu đãi MFN % hoặc null,"source":"nguồn/link ngắn"}]. Không chắc thì null, không bịa.')


def build_body(items, search=True):
    """Chỉ gửi mô tả hàng (không khách/PO/giá)."""
    txt = "\n".join(f"{i}. PN: {it.get('code','')} | {it.get('name','')} | {str(it.get('specs',''))[:300]}" for i, it in enumerate(items, 1))
    b = {"system_instruction": {"parts": [{"text": PROMPT}]}, "contents": [{"role": "user", "parts": [{"text": txt}]}],
         "generationConfig": {"temperature": 0.1, "maxOutputTokens": 2048}}
    if search: b["tools"] = [{"google_search": {}}]
    return b


def parse(txt, n):
    m = re.search(r"\[.*\]", str(txt or ""), re.S)
    if not m: raise RuntimeError("AI không trả JSON")
    out = {}
    for d in json.loads(m[0]):
        try: i = int(d.get("i")) - 1
        except Exception: continue
        if 0 <= i < n:
            kg = num(d.get("kg"), 0) or None
            hs = re.sub(r"\D", "", str(d.get("hs_code") or ""))
            tx = d.get("tax_pct"); tx = None if tx is None or str(tx).strip() == "" else num(tx, None)
            out[i] = {"kg": kg if kg and 0 < kg < 50000 else None, "hs": hs if 4 <= len(hs) <= 10 else "",
                      "tax": tx if tx is not None and 0 <= tx <= 100 else None, "src": str(d.get("source") or "")[:120]}
    return out


@st.cache_data(show_spinner=False, ttl=30 * 86400, max_entries=300)
def _ask_cached(items_json, _key, model=""):
    import erp_help_ai as A
    items = json.loads(items_json)
    for search in (True, False):   # model không hỗ trợ Google Search → hỏi lại không kèm
        for m in ([model] if model else []) + list(A.MODELS):
            try: txt = A._post(_key, m, build_body(items, search), 45)
            except RuntimeError as e:
                if search and str(e).startswith("400"): break
                raise
            if txt is not None: return parse(txt, len(items))
    raise RuntimeError("Không có model Gemini nào dùng được")


def ask(items):
    import erp_help_ai as A
    key = A._secret("GEMINI_API_KEY")
    if not key: return None, "chưa thấy GEMINI_API_KEY trong Secrets"
    try: return _ask_cached(json.dumps(items, ensure_ascii=False, sort_keys=True), key, A._secret("GEMINI_MODEL")), ""
    except Exception as e: return None, A.why(e) if str(e)[:3].isdigit() else str(e)[:160]


# ---------- giao diện (PO khách, cạnh ô "Khai báo – áp cho cả PO") ----------
def render(st, df, *, key_of, names, hist_hs, settings, save_setting, save_hs, apply, actor="", can_cfg=True, cols=None,
           source_notes=()):
    """df = bảng PO đang sửa. key_of(code,name), names() = bảng gốc HS, hist_hs(text) -> (hs, tax%) từ lịch sử,
    settings(key) -> dict, save_setting(key, dict, what), save_hs(key, code, name, hs, tax), apply(channel)."""
    C = cols or {}
    cfg = cfg_from(settings(CFG_KEY)); weights = settings(W_KEY) or {}
    S = st.session_state.setdefault("imp_ch", {})
    recs = [r for r in df.to_dict("records") if str(r.get("No")) != "TOTAL" and (r.get("Item code") or r.get("Item name"))]
    if not recs:
        if source_notes:
            with st.popover("ⓘ Nguồn báo giá"):
                for message in source_notes:
                    st.write(message)
        st.caption("Bắt đầu bằng: thêm hàng vào PO → app tự so SH / OZ / DHL.")
        return
    nm = names(); lines, meta = [], []
    for r in recs:
        code, name = str(r.get("Item code") or "").strip(), str(r.get("Item name") or "").strip()
        k = key_of(code, name); sv = nm.get(k) or {}
        qty = num(r.get("Q'ty"), 1) or 1.0; unit = num(r.get("Buying price(VND)")); val = num(r.get("Total buying price(VND)")) or unit * qty
        ai = (S.get("ai") or {}).get(k) or {}
        hs, tax, src = str(sv.get("hs_code") or ""), (num(sv["import_tax_pct"], None) if str(sv.get("import_tax_pct") or "") != "" else None), "Đã lưu"
        if not hs:
            hs, tax = hist_hs(" ".join((name, str(sv.get("customs_name") or ""), str(r.get("SPECS") or ""))))
            src = "Lịch sử khai" if hs else ""
        if not hs and ai.get("hs"): hs, tax, src = ai["hs"], ai.get("tax"), "AI"
        kg = num(weights.get(k), 0) or ai.get("kg")
        ov = (S.get("edit") or {}).get(k) or {}
        if "kg" in ov: kg = ov["kg"] or None
        if "tax" in ov: tax = ov["tax"]
        lines.append({"name": code or name, "qty": qty, "unit": unit, "value": val, "kg": kg, "tax": tax})
        meta.append({"k": k, "code": code, "name": name, "specs": str(r.get("SPECS") or ""), "hs": hs, "src": src,
                     "kg_src": "Đã lưu" if num(weights.get(k), 0) else ("AI" if ai.get("kg") else ""), "ai_src": ai.get("src", "")})
    rev = sum(num(r.get("Total price(VND)")) for r in recs)
    pb = sum(num(r.get("Profit(VND)")) + num(r.get("Import tax(%)")) + num(r.get("Transportation")) for r in recs) if rev else None
    m3 = st.session_state.get("imp_ch_m3", 0.0) or 0.0
    opts, miss = compare(cfg, lines, m3, pb, rev)
    best, why = advise(cfg, opts, miss, include_warnings=False)
    cur = {str(r.get(C.get("decl", "Khai báo")) or "") for r in recs}
    chosen = next(iter(cur)) if len(cur) == 1 else ""
    ch_opt = next((o for o in opts if o["ch"] == chosen), None)
    losing = [o["ch"] for o in opts if flag(cfg, o).startswith("🔴")]
    warnings = []
    if losing:
        if best in losing:
            warnings.append(("error", f"Cả kênh rẻ nhất **{best}** vẫn lỗ {vnd(-opts[0]['profit'])}đ."))
        elif chosen in losing:
            warnings.append(("error", f"Kênh đang chọn **{chosen}** làm PO lỗ {vnd(-ch_opt['profit'])}đ."))
        else:
            warnings.append(("error", f"Kênh đang lỗ theo dữ liệu hiện tại: **{', '.join(losing)}**."))
    if ch_opt and chosen != best and chosen not in losing and ch_opt["total"] > opts[0]["total"]:
        warnings.append(("warning", f"Kênh đang chọn **{chosen}** đắt hơn {best} {vnd(ch_opt['total'] - opts[0]['total'])}đ."))
    if flag(cfg, opts[0]).startswith("⚠"):
        warnings.append(("warning", f"Biên lãi của {best} còn {opts[0]['margin']:.1f}%."))
    if miss["kg"]:
        warnings.append(("warning", f"Thiếu cân nặng ở **{len(miss['kg'])}** mặt hàng. Cước có thể thay đổi khi bổ sung."))
    if miss["hs"]:
        warnings.append(("warning", f"**{len(miss['hs'])}** mặt hàng chưa đủ mã HS hoặc thuế suất. DHL tạm tính {cfg['DHL_tax_unknown']:g}%."))
    if miss["over"]:
        warnings.append(("warning", "Có mặt hàng vượt bậc cuối bảng phí. Kiểm tra lại với SH/OZ."))

    head = st.container(horizontal=True, vertical_alignment="center", gap="small")
    provisional = " tạm tính" if any(miss.values()) else ""
    with head.popover(f"🧭 Gợi ý kênh nhập khẩu: {best} · {vnd(opts[0]['total'])}đ{provisional}"):
        st.markdown(why)
        if st.button("Xem bảng so sánh", key="imp_ch_show_comparison"):
            S["details_revision"] = S.get("details_revision", 0) + 1
    if warnings:
        critical = " · Có kênh lỗ" if losing else ""
        with head.popover(f"🔔 {len(warnings)} mục cần kiểm tra{critical}"):
            for level, message in warnings:
                getattr(st, level)(message)
            if st.button("So sánh kênh · Cân nặng & HS", key="imp_ch_show_checks"):
                S["details_revision"] = S.get("details_revision", 0) + 1
    if source_notes:
        with head.popover("ⓘ Nguồn báo giá"):
            for message in source_notes:
                st.write(message)
    if chosen != best:
        head.button(f"✅ Đồng ý {best}", key="imp_ch_ok", type="primary", on_click=apply, args=(best,))
    else:
        head.caption(f"Đã chọn {best} ✓")
    revision = S.get("details_revision", 0)
    with st.container(key=f"imp_ch_details_{revision}"), st.expander("Chi tiết so sánh · cân nặng · mã HS", expanded=bool(revision)):
        st.dataframe([{"Kênh": o["ch"], "Phí ủy thác/thông quan": vnd(o["fee"]), "Cước": vnd(o["ship"]), "Thuế NK": vnd(o["tax"]),
                       "Tổng chi phí": vnd(o["total"]), "Lãi PO sau kênh": "" if o["profit"] is None else vnd(o["profit"]),
                       "Biên %": "" if o["margin"] is None else f"{o['margin']:.1f}%", "": flag(cfg, o)} for o in opts],
                     hide_index=True, width="stretch")
        st.caption("Lãi PO sau kênh = Profit PO + thuế NK + vận chuyển đang tính trong PO − tổng chi phí kênh (không trừ 2 lần).")
        st.number_input("Thể tích hàng to (m3) – để 0 nếu hàng lẻ tính theo kg", 0.0, 1000.0, step=0.1, key="imp_ch_m3", format="%g", width=320)
        import pandas as pd
        ed = pd.DataFrame([{"Mặt hàng": (m["code"] + " · " + m["name"][:40]).strip(" ·"), "SL": ln["qty"],
                            "Kg / pcs ✎": ln["kg"], "Nguồn kg": m["kg_src"], "Mã HS": m["hs"], "Thuế NK % ✎": ln["tax"],
                            "Nguồn HS": m["src"], "AI tra": m["ai_src"]} for ln, m in zip(lines, meta)])
        out = st.data_editor(ed, hide_index=True, width="stretch", key=f"imp_ch_ed_{S.get('ver', 0)}",
                             disabled=[c for c in ed.columns if not c.endswith("✎")])
        edit = {}
        for m, (_, r), ln in zip(meta, out.iterrows(), lines):
            kg_n = num(r["Kg / pcs ✎"], 0) or None; tx = r["Thuế NK % ✎"]
            tx = None if tx is None or str(tx) in ("", "nan", "None") else num(tx, None)
            d = {}
            if kg_n != ln["kg"]: d["kg"] = kg_n
            if tx != ln["tax"]: d["tax"] = tx
            if d: edit[m["k"]] = {**(S.get("edit") or {}).get(m["k"], {}), **d}
        if edit:
            S["edit"] = {**(S.get("edit") or {}), **edit}; st.rerun()
        b = st.container(horizontal=True)
        if b.button("✨ Tìm cân nặng & HS (AI tra internet)", key="imp_ch_ai"):
            need = [m for m, ln in zip(meta, lines) if not ln["kg"] or not m["hs"]]
            if not need: st.toast("Đủ cân nặng + mã HS rồi.")
            else:
                with st.spinner("AI đang tra part number…"):
                    res, err = ask([{"code": m["code"], "name": m["name"], "specs": m["specs"]} for m in need])
                if res is None: st.warning("AI chưa tra được: " + err + ". Nhập tay cân nặng / thuế ở bảng trên.")
                else:
                    S["ai"] = {**(S.get("ai") or {}), **{need[i]["k"]: v for i, v in res.items()}}; S["ver"] = S.get("ver", 0) + 1; st.rerun()
        if b.button("💾 Lưu cân nặng & HS cho mã hàng", key="imp_ch_save"):
            w2 = dict(weights); n_hs = 0
            for m, ln in zip(meta, lines):
                if ln["kg"] and m["k"]: w2[m["k"]] = round(ln["kg"], 4)
                if m["k"] and m["hs"] and (m["src"] in ("AI", "Lịch sử khai") or "tax" in (S.get("edit") or {}).get(m["k"], {})):
                    try: save_hs(m["k"], m["code"], m["name"], m["hs"], ln["tax"]); n_hs += 1
                    except Exception as e: st.error(f"{m['name'][:40]}: chưa lưu được HS – {str(e)[:120]}")
            if w2 != weights: save_setting(W_KEY, w2, "cân nặng mặt hàng")
            S.pop("edit", None); S["ver"] = S.get("ver", 0) + 1
            st.toast(f"Đã lưu cân nặng{f' + {n_hs} mã HS' if n_hs else ''}"); st.rerun()
        if can_cfg:
            with st.popover("⚙️ Bảng phí SH / OZ / DHL"):
                t = pd.DataFrame(cfg["tiers"], columns=TIER_COLS)
                t2 = st.data_editor(t, num_rows="dynamic", hide_index=True, key="imp_ch_tiers", width="stretch")
                st.caption("SH = phí cố định + phí/pcs × số pcs · OZ = (cố định + phí/pcs) × số pcs. Bậc theo trị giá mua 1 pcs.")
                new = {"tiers": t2.fillna(0).values.tolist(),
                       "count_by": st.radio("Nhân phí theo", ["pcs", "dòng hàng"], index=0 if cfg["count_by"] == "pcs" else 1,
                                            horizontal=True, key="imp_ch_cnt").replace("dòng hàng", "line")}
                g = st.columns(3)
                for i, (f, lab) in enumerate(NUM_FIELDS): new[f] = g[i % 3].number_input(lab, value=float(cfg[f]), key=f"imp_ch_{f}", format="%g")
                if st.button("💾 Lưu bảng phí", key="imp_ch_cfg_save", type="primary"):
                    save_setting(CFG_KEY, cfg_from(new), "bảng phí kênh nhập khẩu"); st.toast("Đã lưu bảng phí"); st.rerun()
