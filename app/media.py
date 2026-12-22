"""Text-to-speech, Facebook Page publishing and scheduling."""
import shutil, datetime as dt
from zoneinfo import ZoneInfo
import httpx
from sqlalchemy import select, update, delete, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from .core import *
from . import video, youtube, instagram, tiktok, extras

class Schedule(Base):
    __tablename__ = "schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    content_id: Mapped[int]
    kind: Mapped[str] = mapped_column(String(20))
    due: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))

def tts(text):
    key, model, voice = env("TTS_API_KEY"), env("TTS_MODEL"), env("TTS_VOICE")
    if not (key and model and voice): raise RuntimeError("TTS_API_KEY / TTS_MODEL / TTS_VOICE সেট করা নেই")
    spoken = "\n".join(l for l in text.splitlines() if not l.strip().startswith("#")).replace("*", "")
    r = httpx.post(env("TTS_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/audio/speech",
        headers={"Authorization": f"Bearer {key}"}, json={"model": model, "voice": voice, "input": spoken[:4000]}, timeout=120)
    r.raise_for_status()
    return r.content

def make(body, ratio="9:16", voice=False):
    return video.render(body, ratio, audio=tts(body) if voice else None, **extras.brand())

def youtube_post(body, kind):
    try: out = make(body, voice=kind == "yt_voice")
    except Exception as e: raise Rejected(f"ভিডিও তৈরি হয়নি ({type(e).__name__})")
    try: return youtube.upload(out, body)
    finally: shutil.rmtree(out.parent, ignore_errors=True)

def facebook(body, kind):
    page, token = env("FB_PAGE_ID"), env("FB_PAGE_TOKEN")
    if not (page and token): raise Rejected("FB_PAGE_ID / FB_PAGE_TOKEN সেট করা নেই")
    auth = {"Authorization": f"Bearer {token}"}
    if kind == "text":
        r = httpx.post(f"https://graph.facebook.com/{page}/feed", headers=auth, data={"message": body}, timeout=60)
    else:
        try: out = make(body, voice=kind == "voice")
        except Exception as e: raise Rejected(f"ভিডিও তৈরি হয়নি ({type(e).__name__})")
        try:
            with out.open("rb") as f:
                r = httpx.post(f"https://graph-video.facebook.com/{page}/videos", headers=auth,
                    data={"description": body[:2000]}, files={"source": ("video.mp4", f, "video/mp4")}, timeout=300)
        finally: shutil.rmtree(out.parent, ignore_errors=True)
    if 400 <= r.status_code < 500: raise Rejected(f"Facebook HTTP {r.status_code}: {r.json().get('error', {}).get('message', '')[:200]}")
    r.raise_for_status()
    if not r.json().get("id"): raise ValueError("no id")
    return r.json()["id"]

def post(body, kind):
    if kind.startswith("yt"): return f"YouTube id {youtube_post(body, kind)}"
    if kind.startswith("tt"):
        try: out = make(body, voice=kind == "tt_voice")
        except Exception as e: raise Rejected(f"ভিডিও তৈরি হয়নি ({type(e).__name__})")
        try: return f"TikTok inbox {tiktok.upload(out)}"
        finally: shutil.rmtree(out.parent, ignore_errors=True)
    if not kind.startswith("ig"): return f"Facebook id {facebook(body, kind)}"
    try: out = make(body, voice=kind == "ig_voice")
    except Exception as e: raise Rejected(f"ভিডিও তৈরি হয়নি ({type(e).__name__})")
    try: return f"Instagram id {instagram.upload(out, body)}"
    finally: shutil.rmtree(out.parent, ignore_errors=True)

def publish(cid, kind, expected="approved"):
    with DB.begin() as s:  # atomic claim, so nothing is posted twice
        claimed = s.execute(update(Content).where(Content.id == cid, Content.status == expected)
            .values(status="publishing", error="")).rowcount
        if claimed: body = s.get(Content, cid).body
    if not claimed: return
    try:
        note, error = post(body, kind), ""
        status = "tiktok_inbox" if kind.startswith("tt") else "published"
    except Rejected as e: status, error, note = "approved", str(e), str(e)
    except Exception:
        status, note = "publish_unknown", "ফলাফল অনিশ্চিত; আবার পোস্টের আগে Page/Channel দেখুন"; error = note
    with DB.begin() as s:
        c = s.get(Content, cid); c.status, c.error = status, error
    log(f"content #{cid}: {note}")

def set_schedule(cid, kind, when):
    due = dt.datetime.fromisoformat(when).replace(tzinfo=ZoneInfo(env("TIMEZONE", "Asia/Dhaka"))).astimezone(dt.timezone.utc)
    if due <= now(): raise ValueError("past")
    with DB.begin() as s:
        if not s.execute(update(Content).where(Content.id == cid, Content.status == "approved").values(status="scheduled")).rowcount:
            return False
        s.add(Schedule(content_id=cid, kind=kind, due=due))
    return True

def cancel(cid):
    with DB.begin() as s: s.execute(delete(Schedule).where(Schedule.content_id == cid))

def run_due():
    with DB() as s: jobs = s.scalars(select(Schedule).where(Schedule.due <= now())).all()
    for j in jobs:
        publish(j.content_id, j.kind, expected="scheduled")
        with DB.begin() as s: s.execute(delete(Schedule).where(Schedule.id == j.id))
    return len(jobs)
