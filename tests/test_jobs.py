import re
from fastapi.testclient import TestClient
from app import jobs, providers
from app.core import *
from app.main import app

def test_flow_queue_and_pages(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "test-password"); monkeypatch.setenv("USE_WORKER", "true")
    monkeypatch.setattr(providers, "chat", lambda m: "output")
    with TestClient(app) as c:
        Base.metadata.create_all(engine)
        page = c.post("/login", data={"password": "test-password"}).text
        token = re.search(r'name="token" value="([^"]+)', page)[1]
        c.post("/flows", data={"token": token, "name": "full", "steps": ["social", "review"]})
        c.post("/create", data={"token": token, "command": "topic", "flow": "full"})
        assert jobs.run_next() and not jobs.run_next()
        with DB() as s: assert s.query(jobs.Note).count() == 2
        assert "Agent: review" in c.get("/dashboard").text
        assert c.get("/flows").status_code == 200 and c.get("/analytics").status_code == 200
