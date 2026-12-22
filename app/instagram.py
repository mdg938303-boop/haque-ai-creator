"""Instagram Reels via resumable upload (no public video URL needed)."""
import time
import httpx
from .core import *

def check(r):
    if 400 <= r.status_code < 500: raise Rejected(f"Instagram HTTP {r.status_code}: {r.text[:200]}")
    r.raise_for_status()
    return r.json()

def upload(path, caption):
    user, token = env("IG_USER_ID"), env("IG_TOKEN") or env("FB_PAGE_TOKEN")
    if not (user and token): raise Rejected("IG_USER_ID / IG_TOKEN সেট করা নেই")
    api, auth = "https://graph.facebook.com", {"Authorization": f"Bearer {token}"}
    try:  # nothing is public until media_publish, so failures here are safe to retry
        box = check(httpx.post(f"{api}/{user}/media", headers=auth, timeout=60,
            data={"media_type": "REELS", "upload_type": "resumable", "caption": caption[:2200]}))
        data = path.read_bytes()
        check(httpx.post(box["uri"], content=data, timeout=300,
            headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))}))
        for _ in range(30):
            status = check(httpx.get(f"{api}/{box['id']}", headers=auth, params={"fields": "status_code"}, timeout=30)).get("status_code")
            if status == "FINISHED": break
            if status in ("ERROR", "EXPIRED"): raise Rejected(f"Instagram processing {status}")
            time.sleep(10)
        else: raise Rejected("Instagram processing শেষ হয়নি")
    except (httpx.HTTPError, KeyError) as e: raise Rejected(f"Instagram upload failed ({type(e).__name__})")
    return check(httpx.post(f"{api}/{user}/media_publish", headers=auth, data={"creation_id": box["id"]}, timeout=60))["id"]
