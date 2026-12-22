import io, subprocess, imageio_ffmpeg
from PIL import Image
from fastapi.testclient import TestClient
from app import video
from app.core import *
from app.main import app

def test_video_brand_telegram_calendar(tmp_path, monkeypatch):
    logo, mp3 = io.BytesIO(), tmp_path / "m.mp3"
    Image.new("RGB", (50, 50), "red").save(logo, "PNG")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-f", "lavfi", "-i", "sine=duration=1", str(mp3)], check=True, capture_output=True)
    out = video.render("বাংলা", seconds=1, intro="শুরু", outro="শেষ", logo=logo.getvalue(), music=mp3.read_bytes(), audio=mp3.read_bytes())
    assert out.stat().st_size > 1000
    for k, v in {"TELEGRAM_WEBHOOK_SECRET": "s", "TELEGRAM_ALLOWED_IDS": "7", "TELEGRAM_BOT_TOKEN": "", "ADMIN_PASSWORD": "test-password"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr("app.main.tg", lambda *a, **k: {})
    with TestClient(app) as c:
        cid = new_item("x")
        with DB.begin() as s: s.get(Content, cid).status = "awaiting_approval"
        c.post("/telegram/webhook", headers={"x-telegram-bot-api-secret-token": "s"},
               json={"message": {"from": {"id": 7}, "chat": {"id": 7}, "text": f"/approve {cid}"}})
        with DB() as s: assert s.get(Content, cid).status == "approved"
        c.post("/login", data={"password": "test-password"})
        assert c.get("/calendar").status_code == 200
        assert c.get("/dashboard").status_code == 200
