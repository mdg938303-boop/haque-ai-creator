import httpx
from app import tiktok
from app.core import *

def test_inbox_upload(tmp_path, monkeypatch):
    Base.metadata.create_all(engine)
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    req = httpx.Request("POST", "https://example.test")
    monkeypatch.setattr(httpx, "post", lambda url, **k: httpx.Response(200, request=req, json={
        "access_token": "a", "refresh_token": "r", "data": {"publish_id": "p1", "upload_url": "https://example.test/up"}}))
    monkeypatch.setattr(httpx, "put", lambda url, **k: httpx.Response(201, request=req))
    tiktok.connect("code")
    f = tmp_path / "v.mp4"; f.write_bytes(b"x")
    assert tiktok.upload(f) == "p1"
