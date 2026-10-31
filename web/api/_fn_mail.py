# Vercel Python: gửi email thử qua Gmail SMTP (env SMTP_USER, SMTP_PASSWORD = App Password). POST {to:[...], subject, html}
import hashlib, json, os, re, smtplib, ssl
from email.mime.text import MIMEText
from http.server import BaseHTTPRequestHandler

KEY = hashlib.sha256(os.environ.get("GOOGLE_CLIENT_SECRET", "").encode()).hexdigest()

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not os.environ.get("GOOGLE_CLIENT_SECRET") or self.headers.get("x-key") != KEY:
            self.send_response(401); self.end_headers(); return
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
            u, pw = os.environ.get("SMTP_USER", ""), re.sub(r"\s+", "", os.environ.get("SMTP_PASSWORD", ""))
            if not u or not pw: raise ValueError("Chưa cài SMTP_USER / SMTP_PASSWORD trên Vercel.")
            m = MIMEText(d["html"], "html", "utf-8"); m["Subject"] = d["subject"]; m["From"] = u; m["To"] = ", ".join(d["to"])
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=20) as s:
                s.login(u, pw); s.sendmail(u, d["to"], m.as_string())
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
        except Exception as e:
            self.send_response(422); self.end_headers(); self.wfile.write(str(e)[:300].encode())
