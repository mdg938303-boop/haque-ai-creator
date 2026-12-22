"""Agents, workflows and the persistent job queue."""
import json
from sqlalchemy import String, Text, select, update
from sqlalchemy.orm import Mapped, mapped_column
from .core import *
from . import providers, media

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))
    payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="queued")

class Flow(Base):
    __tablename__ = "flows"
    name: Mapped[str] = mapped_column(String(50), primary_key=True)
    steps: Mapped[str] = mapped_column(String(100))

class Note(Base):
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    content_id: Mapped[int]
    agent: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)

# research and writing happen in core.generate; these agents run on the finished draft
AGENTS = {
    "social": "Write separate captions and hashtags for Facebook, YouTube, Instagram and TikTok, in the draft's language.",
    "review": "List claims in the draft that are uncertain or need checking, in the draft's language. Do not say anything is verified.",
}

def worker_on(): return env("USE_WORKER") == "true"

def do_generate(cid, topic="", steps="", chat=None):
    body, error = generate(cid, topic if "research" in steps.split(",") or not steps else "")
    for name in steps.split(","):
        if error or name not in AGENTS: continue
        try: text = providers.chat([{"role": "system", "content": AGENTS[name]}, {"role": "user", "content": body}])
        except Exception as e: text = f"agent ব্যর্থ ({type(e).__name__})"
        with DB.begin() as s: s.add(Note(content_id=cid, agent=name, text=text))
    if chat:
        from .main import tg
        tg("sendMessage", chat_id=chat, text=f"❌ #{cid}: {error}" if error else f"✅ #{cid} অনুমোদনের অপেক্ষায়\n\n{body[:3500]}")

RUN = {"generate": do_generate, "publish": media.publish}

def dispatch(bg, kind, **args):
    if not worker_on(): return bg.add_task(RUN[kind], **args)
    with DB.begin() as s: s.add(Job(kind=kind, payload=json.dumps(args)))

def run_next():
    with DB.begin() as s:
        job = s.scalars(select(Job).where(Job.status == "queued").order_by(Job.id).limit(1)).first()
        if not job or not s.execute(update(Job).where(Job.id == job.id, Job.status == "queued").values(status="running")).rowcount:
            return False
    try: RUN[job.kind](**json.loads(job.payload)); status = "done"
    except Exception as e: status = "failed"; log(f"job #{job.id} failed: {type(e).__name__}")
    with DB.begin() as s: s.get(Job, job.id).status = status
    return True
