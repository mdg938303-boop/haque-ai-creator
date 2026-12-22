"""Likes, comments and views for recent posts, where the platform allows."""
import re
import httpx
from sqlalchemy import select
from .core import *

def stats(platform, pid):
    if platform == "YouTube":
        r = httpx.get("https://www.googleapis.com/youtube/v3/videos", timeout=15,
            params={"part": "statistics", "id": pid, "key": env("YOUTUBE_API_KEY")})
        r.raise_for_status()
        s = r.json()["items"][0]["statistics"]
        return f"views {s.get('viewCount', 0)}, likes {s.get('likeCount', 0)}, comments {s.get('commentCount', 0)}"
    ig = platform == "Instagram"
    token = (env("IG_TOKEN") if ig else "") or env("FB_PAGE_TOKEN")
    r = httpx.get(f"https://graph.facebook.com/{pid}", timeout=15, headers={"Authorization": f"Bearer {token}"},
        params={"fields": "like_count,comments_count" if ig else "likes.summary(true).limit(0),comments.summary(true).limit(0)"})
    r.raise_for_status()
    j = r.json()
    likes = j.get("like_count") if ig else j["likes"]["summary"]["total_count"]
    comments = j.get("comments_count") if ig else j["comments"]["summary"]["total_count"]
    return f"likes {likes}, comments {comments}"

def recent():
    with DB() as s: logs = s.scalars(select(Log).order_by(Log.id.desc()).limit(500)).all()
    found = [m for l in logs if (m := re.match(r"content #(\d+): (YouTube|Facebook|Instagram) id (\S+)", l.message))][:10]
    out = []
    for m in found:
        cid, platform, pid = m.groups()
        try: result = stats(platform, pid)
        except Exception: result = "তথ্য পাওয়া যায়নি"
        out.append((cid, platform, result))
    return out
