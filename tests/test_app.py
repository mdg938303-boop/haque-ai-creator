import os, re
os.environ.update(DATABASE_URL="sqlite:////tmp/t.db", ADMIN_PASSWORD="test-password", TELEGRAM_WEBHOOK_SECRET="s", API_KEY="k", AI_API_KEY="")
from fastapi.testclient import TestClient
from app.main import app
from app import video

def test_flow():
    with TestClient(app) as c:
        assert c.get("/health").json() == {"status": "ok"}
        assert c.get("/dashboard", follow_redirects=False).status_code == 303
        assert c.post("/login", data={"password": "no"}).status_code == 401
        page = c.post("/login", data={"password": "test-password"}).text
        token = re.search(r'name="token" value="([^"]+)', page)[1]
        assert c.post("/create", data={"command": "hello"}).status_code == 403
        assert "কোনো AI provider" in (c.post("/create", data={"command": "প্রযুক্তি ভিডিও", "token": token}), c.get("/dashboard").text)[1]
        assert c.post("/content/1/approve", data={"token": token}).status_code == 409
        c.post("/content/1/save", data={"token": token, "body": "বাংলাদেশ"})
        assert c.post("/content/1/approve", data={"token": token}).status_code == 200
        assert c.get("/content/1/video").content[4:8] == b"ftyp"
        assert c.post("/telegram/webhook", json={}).status_code == 403
        assert c.post("/api/command", json={"command": "hello"}).status_code == 401
        c.post("/logout", data={"token": token})
        assert c.get("/dashboard", follow_redirects=False).status_code == 303
