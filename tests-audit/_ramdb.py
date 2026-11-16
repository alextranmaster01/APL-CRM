"""Supabase giả trong RAM (không ra mạng). Có thể nạp bản chụp JSON ở thư mục realdb/ cạnh file (KHÔNG commit dữ liệu thật)."""
import json, os, re, glob, copy, hashlib, datetime as dt

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "realdb")
WRITES = []          # nhật ký ghi (để kiểm app có ghi bất thường khi chỉ MỞ trang)


class Res:
    def __init__(self, data, count=None): self.data, self.count = data, count


def _cmp(v): return "" if v is None else (v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v))


class Q:
    def __init__(self, db, t):
        self.db, self.t, self.op, self.payload, self.f, self.ord, self.rng, self.lim, self.cols, self.cnt, self.one = db, t, "select", None, [], [], None, None, "*", None, False
        self.on_conflict = None

    # ----- builders
    def select(self, cols="*", count=None, **k): self.op = "select" if self.op == "select" else self.op; self.cols, self.cnt = cols, count; return self
    def insert(self, rows, **k): self.op, self.payload = "insert", rows; return self
    def upsert(self, rows, on_conflict=None, **k): self.op, self.payload, self.on_conflict = "upsert", rows, on_conflict; return self
    def update(self, p, **k): self.op, self.payload = "update", p; return self
    def delete(self, **k): self.op = "delete"; return self
    def _add(self, fn): self.f.append(fn); return self
    def eq(self, c, v): return self._add(lambda r: str(r.get(c)) == str(v) if not isinstance(v, bool) else r.get(c) == v)
    def neq(self, c, v): return self._add(lambda r: str(r.get(c)) != str(v))
    def gt(self, c, v): return self._add(lambda r: r.get(c) is not None and _num(r.get(c)) > _num(v))
    def gte(self, c, v): return self._add(lambda r: r.get(c) is not None and _num(r.get(c)) >= _num(v))
    def lt(self, c, v): return self._add(lambda r: r.get(c) is not None and _num(r.get(c)) < _num(v))
    def lte(self, c, v): return self._add(lambda r: r.get(c) is not None and _num(r.get(c)) <= _num(v))
    def in_(self, c, vs): s = {str(x) for x in vs}; return self._add(lambda r: str(r.get(c)) in s)
    def is_(self, c, v): return self._add(lambda r: (r.get(c) is None) if str(v).lower() in ("null", "none") else r.get(c) == v)
    def like(self, c, p): rx = _like(p, False); return self._add(lambda r: bool(rx.match(str(r.get(c) or ""))))
    def ilike(self, c, p): rx = _like(p, True); return self._add(lambda r: bool(rx.match(str(r.get(c) or ""))))
    def match(self, d): [self.eq(k, v) for k, v in d.items()]; return self
    def contains(self, c, v): return self._add(lambda r: all(x in (r.get(c) or []) for x in (v if isinstance(v, list) else [v])))
    def filter(self, c, op, v): return getattr(self, op)(c, v) if hasattr(self, op) else self
    def or_(self, *a, **k): return self
    def not_(self, *a, **k): return self
    def order(self, c, desc=False, **k): self.ord.append((c, desc)); return self
    def range(self, a, b): self.rng = (a, b); return self
    def limit(self, n): self.lim = n; return self
    def single(self): self.one = True; return self
    def maybe_single(self): self.one = True; return self

    def execute(self):
        rows = self.db.setdefault(self.t, [])
        if self.op == "insert" or self.op == "upsert":
            out = []
            for r in (self.payload if isinstance(self.payload, list) else [self.payload]):
                r = dict(r); r.setdefault("id", _next_id(rows)); r.setdefault("created_at", dt.datetime.now(dt.timezone.utc).isoformat())
                if self.t == "crm_save_locks" and any(x.get("lock_key") == r.get("lock_key") for x in rows):
                    raise Exception("duplicate key value violates unique constraint (23505)")
                rows.append(r); out.append(dict(r))
            WRITES.append((self.op, self.t, len(out))); return Res(out)
        hit = [r for r in rows if all(f(r) for f in self.f)]
        if self.op == "update":
            for r in hit: r.update(self.payload)
            WRITES.append(("update", self.t, len(hit))); return Res([dict(r) for r in hit])
        if self.op == "delete":
            self.db[self.t] = [r for r in rows if r not in hit]
            WRITES.append(("delete", self.t, len(hit))); return Res([dict(r) for r in hit])
        for c, desc in reversed(self.ord):
            hit.sort(key=lambda r: (r.get(c) is None, _cmp(r.get(c)) if not isinstance(_cmp(r.get(c)), str) else 0, str(_cmp(r.get(c)))), reverse=desc)
        n = len(hit)
        if self.rng: hit = hit[self.rng[0]: self.rng[1] + 1]
        if self.lim is not None: hit = hit[: self.lim]
        if self.cols and self.cols != "*" and "(" not in self.cols:
            cs = [c.strip() for c in self.cols.split(",")]
            js = {}   # PostgREST "alias:col->key" (đọc 1 khoá JSON)
            for c in list(cs):
                if "->" in c:
                    a, path = c.split(":", 1) if ":" in c.split("->")[0] else (c.split("->")[-1], c)
                    col, key = path.split("->", 1); js[a] = (col, [k.strip("'>") for k in key.split("->")]); cs[cs.index(c)] = a
            for c in cs:
                if c in js: continue
                if hit and c not in hit[0] and c not in self.db.get("__cols__", {}).get(self.t, set()):
                    raise Exception(f'column {self.t}.{c} does not exist')
            hit = [{c: (_jpath(r.get(js[c][0]), js[c][1]) if c in js else r.get(c)) for c in cs} for r in hit]
            if not hit and self.t in self.db.get("__cols__", {}) and any(c not in self.db["__cols__"][self.t] for c in cs):
                raise Exception(f"column of {self.t} does not exist")
        data = copy.deepcopy(hit)
        if self.one: data = data[0] if data else None
        return Res(data, n if self.cnt else None)


def _jpath(v, keys):
    for k in keys: v = v.get(k) if isinstance(v, dict) else None
    return v


def _num(v):
    try: return float(v)
    except Exception: return str(v)


def _like(p, ci):
    rx = "^" + re.escape(str(p)).replace("%", ".*").replace("_", ".") + "$"
    return re.compile(rx, re.I | re.S if ci else re.S)


def _next_id(rows):
    return max([int(r["id"]) for r in rows if isinstance(r.get("id"), int)] or [0]) + 1


class RPC:
    def __init__(self, name, args): self.name, self.args = name, args
    def execute(self):
        if self.name == "crm_recovery_generation": return Res("ram-0")   # RPC chỉ đọc (kiểm phiên dữ liệu khi mở app)
        WRITES.append(("rpc", self.name, 0))
        raise Exception(f"rpc {self.name} không chạy trong bản giả (chỉ đọc)")


class Client:
    def __init__(self):
        self.db = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(os.path.join(D, "*.json"))}
        cols = {}
        for t, rows in self.db.items():
            if rows: cols[t] = set(rows[0])
        self.db["__cols__"] = cols
        users = [("audit_gd", "Giám đốc"), ("audit_sales", "Sales"), ("audit_kt", "Kế toán"), ("audit_admin", "Admin")]
        self.db.setdefault("crm_users", [])
        self.db["crm_users"] += [{"id": 900 + i, "username": u, "role": r, "full_name": u, "active": "Y", "pw_hash": ""} for i, (u, r) in enumerate(users)]
        far = (dt.datetime.now() + dt.timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        self.db["crm_sessions"] = [{"id": i + 1, "token_hash": hashlib.sha256(f"tok-{u}".encode()).hexdigest(), "username": u, "expires_at": far}
                                   for i, (u, _) in enumerate(users)]

    def table(self, t): return Q(self.db, t)
    from_ = table
    def rpc(self, name, args=None, **k): return RPC(name, args)


_CLIENT = None
def create_client(*a, **k):
    global _CLIENT
    if _CLIENT is None: _CLIENT = Client()
    return _CLIENT


def _fix_apptest_single_select():
    """AppTest (Streamlit 1.52) coi mọi ButtonGroup là chọn nhiều: st.segmented_control/st.pills chọn 1 có giá trị str
    -> lần chạy lại lặp từng ký tự ('content: "T" is not in list'). Trình duyệt thật không lỗi; chỉ vá bộ test."""
    try: from streamlit.testing.v1.element_tree import ButtonGroup
    except Exception: return
    if getattr(ButtonGroup, "_single_ok", False): return
    _val = ButtonGroup.value.fget
    ButtonGroup.value = property(lambda self: (lambda v: [] if v is None else v if isinstance(v, (list, tuple)) else [v])(_val(self)))
    ButtonGroup._single_ok = True


_fix_apptest_single_select()
