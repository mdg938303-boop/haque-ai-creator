import httpx
from app import instagram

def test_reel(tmp_path, monkeypatch):
    monkeypatch.setenv("IG_USER_ID", "1"); monkeypatch.setenv("IG_TOKEN", "t")
    req, calls = httpx.Request("GET", "https://example.test"), []
    def post(url, **k):
        calls.append(url)
        return httpx.Response(200, request=req, json={"id": "c", "uri": "https://example.test/up"})
    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(httpx, "get", lambda url, **k: httpx.Response(200, request=req, json={"status_code": "FINISHED"}))
    f = tmp_path / "v.mp4"; f.write_bytes(b"x")
    assert instagram.upload(f, "caption") == "c"
    assert calls[-1].endswith("/media_publish")
