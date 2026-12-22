import httpx
from app import youtube
from app.core import *

def test_connect_and_upload(tmp_path, monkeypatch):
    Base.metadata.create_all(engine)
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    req = httpx.Request("POST", "https://example.test")
    monkeypatch.setattr(httpx, "post", lambda url, **k: httpx.Response(200, request=req,
        json={"refresh_token": "r", "access_token": "a"}, headers={"location": "https://example.test/up"}))
    monkeypatch.setattr(httpx, "put", lambda url, **k: httpx.Response(200, request=req, json={"id": "vid1"}))
    youtube.connect("code")
    with DB() as s: assert s.get(youtube.Account, "youtube").token != "r"
    f = tmp_path / "v.mp4"; f.write_bytes(b"x")
    assert youtube.upload(f, "# শিরোনাম\nবিবরণ") == "vid1"
