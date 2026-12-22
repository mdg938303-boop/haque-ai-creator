import httpx
from app import research, images

def test_research_and_thumbnail(monkeypatch):
    req = httpx.Request("GET", "https://example.test")
    page = {"title": "T", "extract": "E", "fullurl": "https://example.test/T"}
    monkeypatch.setattr(httpx, "get", lambda url, **k: httpx.Response(200, request=req, json={"query": {"pages": {"1": page}}}))
    notes, sources = research.wikipedia("সুন্দরবন")
    assert "E" in notes and "example.test/T" in sources
    assert images.thumbnail("সুন্দরবন")[:2] == b"\xff\xd8"
