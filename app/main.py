import asyncio, hmac, secrets, shutil, time
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
import httpx
from fastapi import FastAPI, Request, Form, File, UploadFile, HTTPException, BackgroundTasks, Depends
from fastapi.responses import RedirectResponse, FileResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import select, update, func
from starlette.background import BackgroundTask
from starlette.middleware.sessions import SessionMiddleware
from .core import *
from . import media, youtube, tiktok, images, providers, storage, extras, jobs, analytics
from zoneinfo import ZoneInfo

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    if jobs.worker_on():  # the worker owns recovery and scheduling
        yield
        return
    with DB.begin() as s:  # jobs cut off by a restart
        s.execute(update(Content).where(Content.status == "processing").values(status="failed", error="interrupted by restart"))
        s.execute(update(Content).where(Content.status == "publishing").values(status="publish_unknown", error="restart; Page দেখুন"))
    async def scheduler():
        while True:
            try: await asyncio.to_thread(media.run_due)
            except Exception as e: log(f"scheduler: {type(e).__name__}")
            await asyncio.sleep(60)
    task = asyncio.create_task(scheduler())
    yield
    task.cancel()

app = FastAPI(title="HAQUE AI CREATOR", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
secret = env("SECRET_KEY")
app.add_middleware(SessionMiddleware, secret_key=secret if len(secret) >= 32 else secrets.token_hex(32),
    https_only=bool(env("RENDER")), same_site="lax", max_age=8*3600)
pages = Jinja2Templates(directory=Path(__file__).parent / "templates")
attempts = defaultdict(list)

def admin(request: Request):
    if not request.session.get("admin"): raise HTTPException(303, headers={"Location": "/login"})
def csrf(request: Request, token: str = Form("")):
    saved = request.session.get("csrf", "")
    if not saved or not hmac.compare_digest(saved.encode(), token.encode()): raise HTTPException(403, "CSRF check failed")
POST = [Depends(admin), Depends(csrf)]
back = lambda msg="": RedirectResponse(f"/dashboard?msg={msg}", 303)

@app.get("/")
def root(): return RedirectResponse("/dashboard")
@app.get("/health")
def health(): return {"status": "ok"}

@app.get("/login")
def login_page(request: Request): return pages.TemplateResponse(request, "app.html", {"login": True})

@app.post("/login")
def login(request: Request, password: str = Form("")):
    ip = request.client.host
    attempts[ip] = [t for t in attempts[ip] if time.time() - t < 300]
    if len(attempts[ip]) >= 5: raise HTTPException(429, "৫ মিনিট পরে চেষ্টা করুন")
    real = env("ADMIN_PASSWORD")
    if len(real) < 8 or not hmac.compare_digest(password.encode(), real.encode()):
        attempts[ip].append(time.time())
        return pages.TemplateResponse(request, "app.html", {"login": True, "error": "পাসওয়ার্ড মেলেনি"}, status_code=401)
    request.session.clear()
    request.session.update(admin=True, csrf=secrets.token_urlsafe(24))
    return back()

@app.post("/logout", dependencies=POST)
def logout(request: Request):
    request.session.clear(); return RedirectResponse("/login", 303)

@app.get("/dashboard", dependencies=[Depends(admin)])
def dashboard(request: Request, q: str = "", msg: str = ""):
    with DB() as s:
        query = select(Content).order_by(Content.id.desc()).limit(30)
        if q: query = query.where(Content.command.contains(q) | Content.body.contains(q) | Content.id.in_(
            select(extras.Meta.content_id).where(extras.Meta.tags.contains(q) | extras.Meta.category.contains(q))))
        items = s.scalars(query).all()
        flows = s.scalars(select(jobs.Flow)).all()
        notes = s.scalars(select(jobs.Note)).all()
        meta = {x.content_id: x for x in s.scalars(select(extras.Meta))}
        logs = s.scalars(select(Log).order_by(Log.id.desc()).limit(10)).all()
    ready = {"AI provider": providers.candidates(), "Telegram bot": env("TELEGRAM_BOT_TOKEN"),
             "Voice": env("TTS_API_KEY"), "Facebook Page": env("FB_PAGE_TOKEN"),
             "YouTube": youtube.connected(),
             "Instagram": env("IG_USER_ID"),
             "TikTok": tiktok.connected(),
             "স্থায়ী database": env("DATABASE_URL")}
    return pages.TemplateResponse(request, "app.html", {"flows": flows, "notes": notes, "meta": meta, "items": items, "logs": logs, "ready": ready,
        "csrf": request.session["csrf"], "q": q, "msg": msg})

@app.post("/create", dependencies=POST)
def create(bg: BackgroundTasks, command: str = Form(..., min_length=3, max_length=2000), topic: str = Form("", max_length=200), flow: str = Form("")):
    with DB() as s: f = s.get(jobs.Flow, flow)
    jobs.dispatch(bg, "generate", cid=new_item(command), topic=topic.strip(), steps=f.steps if f else ""); return back("কাজ শুরু হয়েছে, একটু পরে পেজ রিফ্রেশ করুন")

@app.post("/content/{cid}/{action}", dependencies=POST)
def act(cid: int, action: str, body: str = Form("")):
    with DB.begin() as s:
        c = s.get(Content, cid)
        if not c: raise HTTPException(404)
        if c.status == "publishing" or (action == "save" and c.status in ("published", "publish_unknown", "tiktok_inbox")):
            raise HTTPException(409, "এই অবস্থায় কাজটি করা যায় না")
        if action == "save" and c.status != "processing": c.body, c.status = body[:20000], "awaiting_approval"
        elif action == "approve" and c.status in ("awaiting_approval", "publish_unknown", "published", "tiktok_inbox"): c.status = "approved"
        elif action in ("reject", "archive") and c.status != "processing": c.status = action + ("ed" if action == "reject" else "d")
        elif action == "unschedule" and c.status == "scheduled": c.status = "approved"
        elif action == "delete":
            s.delete(c); s.query(extras.Meta).filter_by(content_id=cid).delete()
            s.query(jobs.Note).filter_by(content_id=cid).delete()
        else: raise HTTPException(409, "এই অবস্থায় কাজটি করা যায় না")
    media.cancel(cid); log(f"content #{cid}: {action}"); return back("সম্পন্ন")

@app.get("/content/{cid}/video", dependencies=[Depends(admin)])
def make_video(request: Request, cid: int, ratio: str = "9:16", voice: bool = False):
    if voice and request.headers.get("sec-fetch-site") == "cross-site": raise HTTPException(403)
    with DB() as s: c = s.get(Content, cid)
    if not c or not c.body: raise HTTPException(404)
    try: out = media.make(c.body, ratio, voice)
    except Exception as e:
        log(f"video #{cid} failed: {type(e).__name__}"); raise HTTPException(500, "ভিডিও তৈরি হয়নি")
    return FileResponse(out, media_type="video/mp4", filename=f"haque-{cid}.mp4",
        background=BackgroundTask(shutil.rmtree, out.parent, ignore_errors=True))

@app.post("/publish/{cid}", dependencies=POST)
def publish_now(cid: int, bg: BackgroundTasks, kind: str = Form("text"), when: str = Form("")):
    if kind not in ("text", "video", "voice", "yt", "yt_voice", "ig", "ig_voice", "tt", "tt_voice"): raise HTTPException(422)
    if when:
        try: ok = media.set_schedule(cid, kind, when)
        except ValueError: return back("ভবিষ্যতের সময় দিন")
        return back("সময় ঠিক হয়েছে" if ok else "আগে অনুমোদন করুন")
    with DB() as s: c = s.get(Content, cid)
    if not c or c.status != "approved": return back("আগে অনুমোদন করুন")
    jobs.dispatch(bg, "publish", cid=cid, kind=kind)
    return back("পোস্ট করা শুরু হয়েছে, ফলাফল দেখতে রিফ্রেশ করুন")

@app.post("/cron/run")
def cron(request: Request):
    key = env("API_KEY")
    if not key or not hmac.compare_digest(request.headers.get("x-api-key", "").encode(), key.encode()):
        raise HTTPException(401)
    return {"ran": media.run_due()}

@app.post("/youtube/connect", dependencies=POST)
def youtube_connect(request: Request):
    request.session["yt_state"] = secrets.token_urlsafe(24)
    try: return RedirectResponse(youtube.auth_url(request.session["yt_state"]), 303)
    except Rejected as e: return back(str(e))

@app.get("/youtube/callback", dependencies=[Depends(admin)])
def youtube_callback(request: Request, state: str = "", code: str = ""):
    saved = request.session.pop("yt_state", "")
    if not saved or not hmac.compare_digest(saved.encode(), state.encode()): raise HTTPException(403)
    if not code: return back("অনুমতি দেওয়া হয়নি")
    try: youtube.connect(code)
    except Rejected as e: return back(str(e))
    except httpx.HTTPError: return back("Google-এর সাথে সংযোগ হয়নি")
    log("youtube connected"); return back("YouTube যুক্ত হয়েছে")

@app.post("/tiktok/connect", dependencies=POST)
def tiktok_connect(request: Request):
    request.session["tt_state"] = secrets.token_urlsafe(24)
    try: return RedirectResponse(tiktok.auth_url(request.session["tt_state"]), 303)
    except Rejected as e: return back(str(e))

@app.get("/tiktok/callback", dependencies=[Depends(admin)])
def tiktok_callback(request: Request, state: str = "", code: str = ""):
    saved = request.session.pop("tt_state", "")
    if not saved or not hmac.compare_digest(saved.encode(), state.encode()): raise HTTPException(403)
    if not code: return back("অনুমতি দেওয়া হয়নি")
    try: tiktok.connect(code)
    except (Rejected, httpx.HTTPError, ValueError): return back("TikTok যুক্ত হয়নি")
    log("tiktok connected"); return back("TikTok যুক্ত হয়েছে")

@app.post("/content/{cid}/thumbnail/make", dependencies=POST)
def make_thumbnail(cid: int, ai: bool = Form(False)):
    with DB() as s: c = s.get(Content, cid)
    if not c or not c.body: raise HTTPException(404)
    title = next((l for l in c.body.splitlines() if l.strip(" #*")), c.command)
    try: data = images.thumbnail(title, ai)
    except Rejected as e: return back(str(e))
    except Exception as e:
        log(f"thumbnail #{cid} failed: {type(e).__name__}"); return back("ছবি তৈরি হয়নি")
    return Response(data, media_type="image/jpeg", headers={"Content-Disposition": f"attachment; filename=thumb-{cid}.jpg"})

@app.get("/settings", dependencies=[Depends(admin)])
def settings(request: Request, msg: str = ""):
    with DB() as s: counts = s.execute(select(Content.status, func.count()).group_by(Content.status)).all()
    return pages.TemplateResponse(request, "settings.html", {"counts": counts, "providers": providers.rows(),
        "csrf": request.session["csrf"], "msg": msg})

to_settings = lambda msg: RedirectResponse(f"/settings?msg={msg}", 303)

@app.post("/providers", dependencies=POST)
def add_provider(name: str = Form(...), url: str = Form(...), model: str = Form(...), key: str = Form(...)):
    try: providers.add(name, url, model, key)
    except Rejected as e: return to_settings(str(e))
    log("provider added"); return to_settings("যোগ হয়েছে")

@app.post("/providers/{pid}/{action}", dependencies=POST)
def provider_action(pid: int, action: str):
    with DB.begin() as s:
        p = s.get(providers.Provider, pid)
        if not p: raise HTTPException(404)
        if action == "default":
            s.execute(update(providers.Provider).values(default=False)); p.default = True
        elif action == "toggle": p.active = not p.active
        elif action == "delete": s.delete(p)
        elif action != "test": raise HTTPException(404)
    if action == "test":
        try: providers.call(p, [{"role": "user", "content": "Say OK"}])
        except Exception as e: return to_settings(f"ব্যর্থ: {type(e).__name__}")
        return to_settings("সংযোগ ঠিক আছে")
    log(f"provider #{pid}: {action}"); return to_settings("সম্পন্ন")

@app.post("/content/{cid}/video/store", dependencies=POST)
def store_video(cid: int):
    with DB() as s: c = s.get(Content, cid)
    if not c or not c.body: raise HTTPException(404)
    out = None
    try:
        out = media.make(c.body)
        link = storage.save(out, f"videos/{cid}-{secrets.token_hex(4)}.mp4")
    except Rejected as e: return back(str(e))
    except Exception as e:
        log(f"storage #{cid} failed: {type(e).__name__}"); return back("Storage-এ রাখা যায়নি")
    finally:
        if out: shutil.rmtree(out.parent, ignore_errors=True)
    log(f"content #{cid}: video stored"); return RedirectResponse(link, 303)

class Command(BaseModel):
    command: str = Field(min_length=3, max_length=2000)

@app.post("/api/command")
def api_command(data: Command, request: Request, bg: BackgroundTasks):
    key = env("API_KEY")
    if not key or not hmac.compare_digest(request.headers.get("x-api-key", "").encode(), key.encode()):
        raise HTTPException(401)
    cid = new_item(data.command); jobs.dispatch(bg, "generate", cid=cid)
    return {"id": cid, "status": "processing"}

def tg(method, **data):
    try:
        return httpx.post(f"https://api.telegram.org/bot{env('TELEGRAM_BOT_TOKEN')}/{method}", json=data, timeout=20).json()
    except Exception:
        log(f"telegram {method} failed"); return {}

@app.post("/telegram/webhook")
async def webhook(request: Request, bg: BackgroundTasks):
    key = env("TELEGRAM_WEBHOOK_SECRET")
    if not key or not hmac.compare_digest(request.headers.get("x-telegram-bot-api-secret-token", "").encode(), key.encode()):
        raise HTTPException(403)
    m = (await request.json()).get("message") or {}
    user, text = str(m.get("from", {}).get("id", "")), m.get("text", "").strip()
    if not text or user not in [x.strip() for x in env("TELEGRAM_ALLOWED_IDS").split(",") if x.strip()]:
        return {"ok": True}
    chat, cmd = m["chat"]["id"], text.split()[0]
    if cmd in ("/start", "/help"): reply = "লিখুন: /create আপনার নির্দেশ (বা সরাসরি বাংলায় লিখুন)\n/status /queue\n/approve 12, /reject 12, /cancel 12"
    elif cmd in ("/status", "/queue"):
        with DB() as s: rows = s.scalars(select(Content).order_by(Content.id.desc()).limit(8)).all()
        reply = "\n".join(f"#{c.id} {c.status}: {c.command[:40]}" for c in rows) or "কোনো কাজ নেই"
    elif cmd in ("/approve", "/reject", "/cancel"):
        number = text.removeprefix(cmd).strip().lstrip("#")
        action = {"/approve": "approve", "/reject": "reject", "/cancel": "unschedule"}[cmd]
        try: act(int(number), action, ""); reply = f"✅ #{number} সম্পন্ন"
        except ValueError: reply = f"লিখুন: {cmd} 12"
        except HTTPException: reply = "এই অবস্থায় কাজটি করা যায় না"
    else:
        prompt = text.removeprefix(cmd).strip() if cmd == "/create" else text
        if len(prompt) < 3 or prompt.startswith("/"): reply = "এই কমান্ডটি এখনো তৈরি হয়নি, /help দেখুন"
        else:
            cid = new_item(prompt); jobs.dispatch(bg, "generate", cid=cid, chat=chat); reply = f"⏳ কাজ #{cid} শুরু হলো"
    bg.add_task(tg, "sendMessage", chat_id=chat, text=reply)
    return {"ok": True}

@app.post("/telegram/connect", dependencies=POST)
def connect():
    base, key = env("RENDER_EXTERNAL_URL"), env("TELEGRAM_WEBHOOK_SECRET")
    ok = base and key and tg("setWebhook", url=base + "/telegram/webhook", secret_token=key).get("ok")
    return back("Telegram যুক্ত হয়েছে" if ok else "Telegram যুক্ত হয়নি, token ও secret দেখুন")

@app.post("/meta/{cid}", dependencies=POST)
def save_meta(cid: int, category: str = Form("", max_length=50), tags: str = Form("", max_length=200)):
    with DB.begin() as s:
        if not s.get(Content, cid): raise HTTPException(404)
        s.merge(extras.Meta(content_id=cid, category=category, tags=tags))
    return back("সংরক্ষিত")

@app.post("/brand", dependencies=POST)
def save_brand(intro: str = Form("", max_length=200), outro: str = Form("", max_length=200),
               logo: UploadFile | None = File(None), music: UploadFile | None = File(None), clear: bool = Form(False)):
    new = {"intro": intro.encode(), "outro": outro.encode()}
    for name, f, limit in (("logo", logo, 1_000_000), ("music", music, 5_000_000)):
        if not (f and f.filename): continue
        data = f.file.read(limit + 1)
        ok = data.startswith((b"\x89PNG", b"\xff\xd8")) if name == "logo" else data.startswith((b"ID3", b"\xff\xfb", b"\xff\xf3"))
        if len(data) > limit or not ok: return back(f"{name}: ফাইলের ধরন বা আকার ঠিক নেই")
        new[name] = data
    with DB.begin() as s:
        if clear: s.query(extras.Asset).delete()
        for name, data in new.items():
            if data: s.merge(extras.Asset(name=name, data=data))
    return back("ব্র্যান্ড সেটিং সংরক্ষিত")

@app.get("/calendar", dependencies=[Depends(admin)])
def calendar(request: Request):
    zone = ZoneInfo(env("TIMEZONE", "Asia/Dhaka"))
    with DB() as s:
        jobs = s.execute(select(media.Schedule, Content).join(Content, Content.id == media.Schedule.content_id)
            .where(Content.status == "scheduled").order_by(media.Schedule.due)).all()
    days = {}
    for job, c in jobs:
        due = job.due if job.due.tzinfo else job.due.replace(tzinfo=ZoneInfo("UTC"))
        local = due.astimezone(zone)
        days.setdefault(f"{local:%d-%m-%Y}", []).append((f"{local:%H:%M}", job.kind, c))
    return pages.TemplateResponse(request, "calendar.html", {"days": days, "csrf": request.session["csrf"]})

def flow_page(request, stats=None):
    with DB() as s: flows = s.scalars(select(jobs.Flow)).all()
    return pages.TemplateResponse(request, "flows.html", {"flows": flows, "stats": stats, "csrf": request.session["csrf"]})

@app.get("/flows", dependencies=[Depends(admin)])
def flows_view(request: Request): return flow_page(request)

@app.get("/analytics", dependencies=[Depends(admin)])
def analytics_view(request: Request): return flow_page(request, analytics.recent())

@app.post("/flows", dependencies=POST)
def save_flow(name: str = Form(..., max_length=50), steps: list[str] = Form([]), delete: bool = Form(False)):
    with DB.begin() as s:
        if delete:
            old = s.get(jobs.Flow, name)
            if old: s.delete(old)
        else:
            s.merge(jobs.Flow(name=name, steps=",".join(["writer"] + [x for x in steps if x in ("research", "social", "review")])))
    return RedirectResponse("/flows", 303)
