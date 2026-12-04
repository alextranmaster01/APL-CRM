"""Bộ chia tải DÍNH PHIÊN cho nhiều tiến trình Streamlit (HTTP + websocket), chỉ dùng tornado có sẵn trong venv.

Mỗi trình duyệt nhận cookie `apl_w` = số worker; mọi request sau (websocket /_stcore/stream, upload file, media)
đi đúng worker đó -> session_state, file tải lên không bị lạc. Worker chết -> chuyển worker khác còn sống.

python proxy.py --listen 8501 --workers 18601,18602,18603 [--host 127.0.0.1]
"""
import argparse, asyncio, itertools, logging, random

from tornado import httpclient, httpserver, ioloop, web, websocket

COOKIE = "apl_w"
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers",
       "transfer-encoding", "upgrade", "content-length", "content-encoding", "host"}
log = logging.getLogger("proxy")


class Pool:
    def __init__(self, ports, host):
        self.ports, self.host = list(ports), host
        self.alive = {p: True for p in self.ports}
        self.ws = {p: 0 for p in self.ports}          # số websocket đang mở / worker
        self._rr = itertools.cycle(self.ports)

    def pick(self, handler, ws=False):
        want = handler.get_cookie(COOKIE)
        if want and want.isdigit() and int(want) in self.alive and self.alive[int(want)]:
            return int(want)
        live = [p for p in self.ports if self.alive[p]] or self.ports
        p = min(live, key=lambda x: (self.ws[x], random.random()))   # ít phiên nhất
        if not ws: handler.set_cookie(COOKIE, str(p), httponly=True, samesite="Lax")   # websocket: header đã gửi
        return p

    async def health_loop(self):
        cli = httpclient.AsyncHTTPClient()
        while True:
            for p in self.ports:
                try:
                    r = await cli.fetch(f"http://{self.host}:{p}/_stcore/health", request_timeout=5, raise_error=False)
                    ok = r.code == 200
                except Exception:
                    ok = False
                if ok != self.alive[p]: log.warning("worker %s %s", p, "UP" if ok else "DOWN")
                self.alive[p] = ok
            await asyncio.sleep(3)


POOL: Pool = None


class WS(websocket.WebSocketHandler):
    def check_origin(self, origin): return True

    def select_subprotocol(self, subprotocols):
        self._sub = subprotocols
        return subprotocols[0] if subprotocols else None

    async def open(self, *a):
        self.port = POOL.pick(self, ws=True); POOL.ws[self.port] += 1
        hdr = {k: v for k, v in self.request.headers.get_all() if k.lower() not in HOP and not k.lower().startswith("sec-websocket")}
        req = httpclient.HTTPRequest(f"ws://{POOL.host}:{self.port}{self.request.uri}", headers=hdr, request_timeout=30)
        try:
            self.up = await websocket.websocket_connect(req, subprotocols=getattr(self, "_sub", None) or None,
                                                        on_message_callback=self._from_up, max_message_size=1 << 30)
        except Exception as e:
            log.warning("ws connect %s fail %r", self.port, e); self.close(1011); return
        for m in getattr(self, "_pending", []): await self.up.write_message(m, binary=isinstance(m, bytes))
        self._pending = None

    def _from_up(self, m):
        if m is None: self.close(); return
        try: self.write_message(m, binary=isinstance(m, bytes))
        except websocket.WebSocketClosedError: pass

    async def on_message(self, m):
        up = getattr(self, "up", None)
        if up is None: self.__dict__.setdefault("_pending", []).append(m); return
        try: await up.write_message(m, binary=isinstance(m, bytes))
        except websocket.WebSocketClosedError: self.close()

    def on_close(self):
        if hasattr(self, "port"): POOL.ws[self.port] -= 1
        up = getattr(self, "up", None)
        if up is not None: up.close()


class HTTP(web.RequestHandler):
    SUPPORTED_METHODS = ("GET", "HEAD", "POST", "PUT", "DELETE", "PATCH", "OPTIONS")

    async def _go(self):
        port = POOL.pick(self)
        hdr = {k: v for k, v in self.request.headers.get_all() if k.lower() not in HOP}
        body = self.request.body if self.request.method in ("POST", "PUT", "PATCH", "DELETE") else None
        if self.request.method in ("POST", "PUT", "PATCH") and body is None: body = b""
        req = httpclient.HTTPRequest(f"http://{POOL.host}:{port}{self.request.uri}", method=self.request.method,
                                     headers=hdr, body=body, follow_redirects=False, request_timeout=600,
                                     decompress_response=False, allow_nonstandard_methods=True)
        r = await httpclient.AsyncHTTPClient().fetch(req, raise_error=False)
        if r.code == 599: self.set_status(502); self.finish("worker không trả lời"); return
        self.set_status(r.code, r.reason)
        self._headers.pop("Content-Type", None)
        for k, v in r.headers.get_all():
            if k.lower() not in HOP or k.lower() == "content-encoding":
                if k.lower() == "set-cookie": self.add_header(k, v)
                else: self.set_header(k, v)
        if r.body and self.request.method != "HEAD": self.write(r.body)
        self.finish()

    get = head = post = put = delete = patch = options = _go


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", type=int, default=8501); ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--workers", required=True)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    global POOL
    POOL = Pool([int(x) for x in a.workers.split(",")], a.host)
    httpclient.AsyncHTTPClient.configure(None, max_clients=500)
    app = web.Application([(r"/_stcore/stream", WS), (r".*/_stcore/stream", WS), (r".*", HTTP)])
    httpserver.HTTPServer(app, xheaders=True, max_body_size=1 << 30).listen(a.listen, a.bind)
    ioloop.IOLoop.current().spawn_callback(POOL.health_loop)
    log.info("proxy :%s -> %s", a.listen, POOL.ports)
    ioloop.IOLoop.current().start()


if __name__ == "__main__":
    main()
