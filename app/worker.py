"""Background worker: python -m app.worker (run exactly one)."""
import time
from sqlalchemy import update
from .core import *
from . import jobs, media
from .main import app  # registers all tables

def recover():
    Base.metadata.create_all(engine)
    with DB.begin() as s:
        s.execute(update(jobs.Job).where(jobs.Job.status == "running").values(status="failed"))
        s.execute(update(Content).where(Content.status == "processing").values(status="failed", error="worker restart"))
        s.execute(update(Content).where(Content.status == "publishing").values(status="publish_unknown", error="restart; Page দেখুন"))

if __name__ == "__main__":
    recover()
    while True:
        try:
            media.run_due()
            if not jobs.run_next(): time.sleep(5)
        except Exception as e:
            print("worker error:", type(e).__name__, flush=True); time.sleep(10)
