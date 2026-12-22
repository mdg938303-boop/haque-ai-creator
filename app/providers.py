"""AI providers saved from the dashboard. Keys are encrypted; others are tried if one fails."""
import httpx
from sqlalchemy import String, Text, select
from sqlalchemy.orm import Mapped, mapped_column
from .core import *
from .youtube import box

class Provider(Base):
    __tablename__ = "providers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    url: Mapped[str] = mapped_column(String(200))
    model: Mapped[str] = mapped_column(String(100))
    key: Mapped[str] = mapped_column(Text)
    default: Mapped[bool] = mapped_column(default=False)
    active: Mapped[bool] = mapped_column(default=True)
    calls: Mapped[int] = mapped_column(default=0)
    tokens: Mapped[int] = mapped_column(default=0)
    error: Mapped[str] = mapped_column(String(100), default="")

def rows():
    with DB() as s: return s.scalars(select(Provider).order_by(Provider.default.desc(), Provider.id)).all()

def candidates():
    found = [p for p in rows() if p.active]
    if env("AI_API_KEY") and env("AI_MODEL"):
        found.append(Provider(name="environment", url=env("AI_BASE_URL", "https://api.openai.com/v1"), model=env("AI_MODEL"), key=""))
    return found

def add(name, url, model, key):
    if not url.startswith("https://"): raise Rejected("URL অবশ্যই https:// হবে")
    with DB.begin() as s:
        s.add(Provider(name=name[:50], url=url[:200], model=model[:100], key=box().encrypt(key.encode()).decode()))

def call(p, messages):
    key = box().decrypt(p.key.encode()).decode() if p.key else env("AI_API_KEY")
    r = httpx.post(p.url.rstrip("/") + "/chat/completions", headers={"Authorization": f"Bearer {key}"},
        timeout=90, json={"model": p.model, "messages": messages})
    r.raise_for_status()
    j = r.json()
    return j["choices"][0]["message"]["content"], (j.get("usage") or {}).get("total_tokens", 0)

def record(pid, tokens=0, error=""):
    if pid is None: return
    with DB.begin() as s:
        p = s.get(Provider, pid)
        if p: p.calls, p.tokens, p.error = p.calls + 1, p.tokens + tokens, error

def chat(messages):
    last = RuntimeError("কোনো AI provider সেট করা নেই")
    for p in candidates():
        try: text, used = call(p, messages)
        except Exception as e:
            last = e; record(p.id, error=type(e).__name__); log(f"provider {p.name} failed"); continue
        record(p.id, used)
        return text
    raise last
