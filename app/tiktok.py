"""TikTok: upload a video to the creator's inbox as a draft (scope video.upload)."""
from urllib.parse import urlencode
import httpx
from .core import *
from .youtube import Account, box

API = "https://open.tiktokapis.com/v2"

def redirect_uri(): return env("RENDER_EXTERNAL_URL", "http://localhost:8000") + "/tiktok/callback"

def auth_url(state):
    box()
    if not (env("TIKTOK_CLIENT_KEY") and env("TIKTOK_CLIENT_SECRET")): raise Rejected("TIKTOK_CLIENT_KEY / SECRET নেই")
    return "https://www.tiktok.com/v2/auth/authorize/?" + urlencode({"client_key": env("TIKTOK_CLIENT_KEY"),
        "scope": "video.upload", "response_type": "code", "redirect_uri": redirect_uri(), "state": state})

def token(**data):
    """Get tokens, save the newest refresh token, return the access token."""
    r = httpx.post(f"{API}/oauth/token/", timeout=30, data={"client_key": env("TIKTOK_CLIENT_KEY"),
        "client_secret": env("TIKTOK_CLIENT_SECRET"), **data})
    j = r.json() if r.status_code == 200 else {}
    if not (j.get("access_token") and j.get("refresh_token")): raise Rejected("TikTok অনুমতি ব্যর্থ, আবার যুক্ত করুন")
    with DB.begin() as s: s.merge(Account(name="tiktok", token=box().encrypt(j["refresh_token"].encode()).decode()))
    return j["access_token"]

def connect(code): token(code=code, grant_type="authorization_code", redirect_uri=redirect_uri())

def connected():
    with DB() as s: return s.get(Account, "tiktok") is not None

def upload(path):
    with DB() as s: account = s.get(Account, "tiktok")
    if not account: raise Rejected("TikTok যুক্ত করা নেই")
    data = path.read_bytes(); size = len(data)
    if size > 64_000_000: raise Rejected("ভিডিও অনেক বড়")
    try:
        access = token(grant_type="refresh_token", refresh_token=box().decrypt(account.token.encode()).decode())
        r = httpx.post(f"{API}/post/publish/inbox/video/init/", headers={"Authorization": f"Bearer {access}"}, timeout=30,
            json={"source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}})
        if r.status_code != 200: raise Rejected(f"TikTok HTTP {r.status_code}: {r.text[:200]}")
        info = r.json()["data"]
        httpx.put(info["upload_url"], content=data, timeout=300,
            headers={"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size-1}/{size}"}).raise_for_status()
    except Rejected: raise
    except Exception as e: raise Rejected(f"TikTok upload failed ({type(e).__name__})")
    return info["publish_id"]
