import subprocess, imageio_ffmpeg
from app import media
from app.core import *

def test_voice_and_publish(tmp_path, monkeypatch):
    Base.metadata.create_all(engine)
    mp3 = tmp_path / "a.mp3"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-f", "lavfi", "-i", "sine=duration=2", str(mp3)], check=True, capture_output=True)
    monkeypatch.setattr(media, "tts", lambda t: mp3.read_bytes())
    assert media.make("বাংলা", voice=True).stat().st_size > 1000
    posts = []
    monkeypatch.setattr(media, "facebook", lambda b, k: posts.append(b) or "1")
    cid = new_item("x")
    media.publish(cid, "text")
    assert not posts  # not approved
    with DB.begin() as s: s.get(Content, cid).status = "approved"
    assert media.set_schedule(cid, "text", "2099-01-01T10:00")
    with DB.begin() as s: s.query(media.Schedule).update({"due": now()})
    media.run_due(); media.run_due()
    assert len(posts) == 1
    with DB() as s: assert s.get(Content, cid).status == "published"
