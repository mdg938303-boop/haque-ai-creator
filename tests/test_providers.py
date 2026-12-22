import re, httpx
from fastapi.testclient import TestClient
from app import providers
from app.main import app

def test_fallback_and_settings(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 40); monkeypatch.setenv("ADMIN_PASSWORD", "test-password")
    with TestClient(app) as c:
        page = c.post("/login", data={"password": "test-password"}).text
        token = re.search(r'name="token" value="([^"]+)', page)[1]
        for n in ("bad", "good"):
            c.post("/providers", data={"token": token, "name": n, "url": f"https://{n}.test", "model": "m", "key": "secret123"})
        assert "secret123" not in c.get("/settings").text
        assert providers.rows()[0].key != "secret123"
        def post(url, **k):
            req = httpx.Request("POST", url)
            if "bad" in url: return httpx.Response(500, request=req)
            return httpx.Response(200, request=req, json={"choices": [{"message": {"content": "hi"}}]})
        monkeypatch.setattr(httpx, "post", post)
        assert providers.chat([]) == "hi"
