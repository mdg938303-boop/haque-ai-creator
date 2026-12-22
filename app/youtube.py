"""YouTube upload through Google OAuth 2.0. The refresh token is stored encrypted."""
import base64, hashlib
from urllib.parse import urlencode
import httpx
from cryptography.fernet import Fernet
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column
from .core import *

SCOPE = "https://www.googleapis.com/auth/youtube.upload"
TOKEN_URL = "https://oauth2.googleapis.com/token"

class Account(Base):
    __tablename__ = "accounts"
    name: Mapped[str] = mapped_column(String(30), primary_key=True)
    token: Mapped[str] = mapped_column(Text)

def box():
    if len(env("SECRET_KEY")) < 32: raise Rejected("SECRET_KEY কমপক্ষে ৩২ অক্ষর দিন")
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(env("SECRET_KEY").encode()).digest()))

def redirect_uri(): return env("RENDER_EXTERNAL_URL", "http://localhost:8000") + "/youtube/callback"

def connected():
    with DB() as s: return s.get(Account, "youtube") is not None

def auth_url(state):
    box()
    if not (env("GOOGLE_CLIENT_ID") and env("GOOGLE_CLIENT_SECRET")): raise Rejected("GOOGLE_CLIENT_ID / SECRET নেই")
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({"client_id": env("GOOGLE_CLIENT_ID"),
        "redirect_uri": redirect_uri(), "response_type": "code", "scope": SCOPE, "access_type": "offline",
        "prompt": "consent", "state": state})

def token_request(**data):
    r = httpx.post(TOKEN_URL, timeout=30, data={"client_id": env("GOOGLE_CLIENT_ID"), "client_secret": env("GOOGLE_CLIENT_SECRET"), **data})
    if r.status_code != 200: raise Rejected("Google অনুমতি ব্যর্থ, YouTube আবার যুক্ত করুন")
    return r.json()

def connect(code):
    refresh = token_request(code=code, grant_type="authorization_code", redirect_uri=redirect_uri()).get("refresh_token")
    if not refresh: raise Rejected("refresh token পাওয়া যায়নি")
    with DB.begin() as s: s.merge(Account(name="youtube", token=box().encrypt(refresh.encode()).decode()))

def check(r):
    if 400 <= r.status_code < 500: raise Rejected(f"YouTube HTTP {r.status_code}: {r.text[:200]}")
    if r.status_code >= 300: r.raise_for_status()

def upload(path, body):
    with DB() as s: account = s.get(Account, "youtube")
    if not account: raise Rejected("YouTube যুক্ত করা নেই")
    try: refresh = box().decrypt(account.token.encode()).decode()
    except Rejected: raise
    except Exception: raise Rejected("YouTube আবার যুক্ত করুন (SECRET_KEY বদলেছে)")
    access = token_request(refresh_token=refresh, grant_type="refresh_token")["access_token"]
    clean = body.replace("<", "").replace(">", "")
    title = next((l.strip(" #*") for l in clean.splitlines() if l.strip(" #*")), "Video")[:100]
    meta = {"snippet": {"title": title, "description": clean.encode()[:4900].decode(errors="ignore")},
            "status": {"privacyStatus": env("YT_PRIVACY", "private"),
                       "selfDeclaredMadeForKids": env("YT_MADE_FOR_KIDS") == "true"}}
    head = {"Authorization": f"Bearer {access}"}
    start = httpx.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={**head, "X-Upload-Content-Type": "video/mp4"}, json=meta, timeout=30)
    check(start)
    r = httpx.put(start.headers["location"], headers={**head, "Content-Type": "video/mp4"}, content=path.read_bytes(), timeout=300)
    check(r)
    return r.json()["id"]
