import io, re, subprocess, textwrap, tempfile
from pathlib import Path
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FONT = str(Path(__file__).parent / "static" / "bangla.ttf")
SIZES = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (720, 720)}

def render(text, ratio="9:16", seconds=4, audio=None, intro="", outro="", logo=None, music=None):
    """Captioned slide MP4 with optional voice, music, logo, intro and outro."""
    w, h = SIZES.get(ratio, SIZES["9:16"])
    font = ImageFont.truetype(FONT, 40)
    width = 30 if w <= h else 55
    wrap = lambda t: [l for p in t.replace("*", "").splitlines() if p.strip() and not p.startswith("# সূত্র")
                      for l in textwrap.wrap(p.replace("#", ""), width)]
    lines = wrap(text)
    slides = [(lines[i:i+4], False) for i in range(0, len(lines), 4)][:24] or [(["HAQUE AI CREATOR"], False)]
    if intro: slides.insert(0, (wrap(intro)[:6], True))
    if outro: slides.append((wrap(outro)[:6], True))
    d = Path(tempfile.mkdtemp())
    for n, (slide, title) in enumerate(slides):
        im = Image.new("RGB", (w, h), "#0f3d3a")
        draw = ImageDraw.Draw(im)
        y = (h - len(slide) * 66) // 2 if title else h - len(slide) * 66 - h // 10
        if not title: draw.rectangle((0, y - 20, w, y + len(slide) * 66 + 10), fill="#06201e")
        for line in slide:
            draw.text((w // 2, y), line, font=font, fill="#fff6e0", anchor="ma"); y += 66
        if logo:
            mark = Image.open(io.BytesIO(logo)).convert("RGBA"); mark.thumbnail((140, 140))
            im.paste(mark, (w - mark.width - 30, 30), mark)
        im.save(d / f"s{n:02}.png")
    out, exe = d / "video.mp4", imageio_ffmpeg.get_ffmpeg_exe()
    if audio:
        (d / "voice").write_bytes(audio)
        info = subprocess.run([exe, "-i", str(d / "voice")], capture_output=True, text=True).stderr
        hh, mm, ss = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
        seconds = (int(hh) * 3600 + int(mm) * 60 + float(ss)) / len(slides)
    args = [exe, "-y", "-framerate", f"1/{seconds}", "-i", str(d / "s%02d.png")]
    if audio: args += ["-i", str(d / "voice")]
    if music:
        (d / "music").write_bytes(music)
        args += ["-stream_loop", "-1", "-i", str(d / "music")]
    if audio and music:
        args += ["-filter_complex", "[2:a]volume=0.15[m];[1:a][m]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]"]
    if audio or music: args += ["-c:a", "aac"]
    args += ["-t", str(seconds * len(slides)), "-r", "10", "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", "-threads", "1", str(out)]
    subprocess.run(args, check=True, capture_output=True, timeout=300)
    return out
