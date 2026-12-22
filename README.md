# HAQUE AI CREATOR: শুরু থেকে শেষ পর্যন্ত গাইড

ফোনে Chrome ব্যবহার করুন, প্রয়োজনে মেনু থেকে **Desktop site** চালু করুন। Render ও GitHub-এর বোতামের নাম সামান্য বদলাতে পারে।

## ১. যা লাগবে
GitHub অ্যাকাউন্ট, Render অ্যাকাউন্ট, একটি AI provider-এর API key, আর `haque-ai-creator-complete.zip` ফাইল।

## ২. Repository
আগে থেকে `haque-ai-creator` থাকলে সেটিই ব্যবহার করুন। না থাকলে: github.com → **+** → **New repository** → নাম `haque-ai-creator` → **Private** → **Add a README file** টিক → **Create repository**।

## ৩. কোড আপলোড (GitHub Codespaces দিয়ে)
ফোন থেকে ফোল্ডার আপলোড করা কঠিন, তাই এই পদ্ধতি।

1. Repo-তে **Add file → Upload files** → শুধু ZIP ফাইলটি দিন → **Commit changes**।
2. সবুজ **Code** বোতাম → **Codespaces** → **Create codespace on main**।
3. নিচের Terminal-এ এই লাইনগুলো একটি একটি করে চালান:

```
git checkout -b setup
unzip -o haque-ai-creator-complete.zip
cp -a haque-ai-creator/. .
rm -rf haque-ai-creator haque-ai-creator-complete.zip
pip install -r requirements-dev.txt
python -m pytest -q
git add -A
git commit -m "Add HAQUE AI CREATOR"
git push -u origin setup
```

4. Test-এ `passed` না এলে এখানে থামুন এবং error-টি পাঠান।
5. Repo পেজে **Compare & pull request** → **Create pull request** → **Merge pull request**।
6. কাজ শেষে Codespace বন্ধ বা delete করুন (ফ্রি কোটা বাঁচবে)।

আগে থেকে Render যুক্ত থাকলে merge করলেই deploy শুরু হবে। নিচের সেটিং না দেওয়া পর্যন্ত সেটি ব্যর্থ হতে পারে।

## ৪. Database
Render → **New → PostgreSQL** → Web Service-এর region বাছুন → plan বাছুন → তৈরি হলে **Internal Database URL** কপি করুন। Free database ৩০ দিন পরে মেয়াদ শেষ হয়, worker ব্যবহার করলে paid plan নিন।

## ৫. Web Service
পুরনো service থাকলে **Settings** খুলুন। না থাকলে **New → Web Service** → repo যুক্ত করুন।

| ঘর | মান |
|---|---|
| Branch | `main` |
| Language | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"` |
| Health Check Path | `/health` |

## ৬. Environment
| নাম | মান |
|---|---|
| `DATABASE_URL` | ধাপ ৪-এর URL |
| `ADMIN_PASSWORD` | লম্বা, আলাদা পাসওয়ার্ড |
| `SECRET_KEY` | ৩২+ অক্ষর (**Generate** ব্যবহার করতে পারেন); পরে বদলাবেন না |
| `AI_API_KEY`, `AI_MODEL` | আপনার provider থেকে |
| `AI_BASE_URL` | OpenAI ছাড়া অন্য provider হলে |
| `USE_WORKER` | প্রথমে `false` |

API key বা পাসওয়ার্ড কখনো GitHub-এ লিখবেন না।

## ৭. প্রথম পরীক্ষা
**Manual Deploy → Deploy latest commit**। Status **Live** হলে `আপনার-URL/dashboard` খুলুন, লগইন করে একটি ছোট script তৈরি করুন, সম্পাদনা ও অনুমোদন করে ভিডিও ডাউনলোড করুন। বাংলা যুক্তাক্ষর ঠিক আছে কিনা দেখুন।

## ৮. Background Worker (paid)
1. **New → Background Worker** → একই repo, branch ও region → **Starter**।
2. Build: `pip install -r requirements.txt`, Start: `python -m app.worker`
3. Web Service-এর সব environment variable হুবহু দিন।
4. দুই জায়গায় `USE_WORKER=true` দিয়ে আবার deploy করুন।
5. নতুন কাজ `processing` থেকে `awaiting_approval` হলে worker চলছে।

দাম confirm করার আগে দেখে নিন। Worker একটিই চালাবেন।

# অন্যান্য সংযোগ
একটি একটি করে যুক্ত করুন। Worker থাকলে নতুন key দুই service-এই দিন।

## AI provider
`AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL` (OpenAI-compatible) দিন। খরচ/ফ্রি সীমা provider-এর উপর নির্ভর করে।

## Telegram
1. @BotFather → /newbot → token `TELEGRAM_BOT_TOKEN`-এ দিন।
2. `TELEGRAM_WEBHOOK_SECRET`: নিজের বানানো লম্বা লেখা (শুধু A-Z a-z 0-9 _ -)।
3. `TELEGRAM_ALLOWED_IDS`: আপনার numeric ID (@userinfobot থেকে)।
4. Dashboard-এ **Telegram যুক্ত করুন** চাপুন।

## /api/command
`API_KEY` সেট করে `X-API-Key` header ও `{"command":"..."}` পাঠান। পুরনো request format আলাদা হলে মিলিয়ে নিতে হবে।

## কণ্ঠ
`TTS_API_KEY`, `TTS_MODEL`, `TTS_VOICE` (প্রয়োজনে `TTS_BASE_URL`) দিন। Provider বাংলা সমর্থন করে কিনা দেখে নিন। কণ্ঠটি AI-এর, দর্শককে জানান।

## Facebook Page
developers.facebook.com-এ app বানিয়ে `pages_manage_posts`, `pages_read_engagement` অনুমতিসহ Page access token নিন। `FB_PAGE_ID`, `FB_PAGE_TOKEN` দিন। অন্যদের জন্য app চালাতে App Review লাগতে পারে।
অনুমোদিত সম্পূর্ণ লেখাটিই পোস্ট হয়, তাই আগে scene নির্দেশনা ছেঁটে নিন।

## Scheduling
সময় বাংলাদেশ সময় ধরা হয় (`TIMEZONE`)। Free service ঘুমালে পোস্ট দেরি হবে; বাইরের cron থেকে `POST /cron/run` (`X-API-Key`) ডাকতে পারেন।

## YouTube
1. console.cloud.google.com-এ project বানান, **YouTube Data API v3** চালু করুন।
2. OAuth consent screen পূরণ করে নিজের Gmail test user দিন।
3. OAuth Client ID (Web application) বানান। Redirect URI: `আপনার-URL/youtube/callback`
4. `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` দিন, তারপর dashboard-এ **YouTube যুক্ত করুন**।

সীমাবদ্ধতা: Google-এর audit ছাড়া API দিয়ে তোলা ভিডিও private থাকে। Testing অবস্থার app-এ প্রায় ৭ দিন পরে আবার যুক্ত করতে হয়। `YT_PRIVACY` ডিফল্ট `private`। শিশুদের জন্য বানানো হলে `YT_MADE_FOR_KIDS=true` দিন।

## Instagram
Professional (Business/Creator) account একটি Facebook Page-এর সাথে যুক্ত থাকতে হবে। Meta app-এ `instagram_basic`, `instagram_content_publish`, `pages_read_engagement` অনুমতি নিন। `IG_USER_ID` দিন; আলাদা token হলে `IG_TOKEN`, নাহলে `FB_PAGE_TOKEN` ব্যবহার হয়। ভিডিও সরাসরি Meta-তে যায়, storage লাগে না।

## TikTok
developers.tiktok.com-এ app বানিয়ে Login Kit ও Content Posting API যোগ করুন, `video.upload` scope নিন। Redirect URI: `আপনার-URL/tiktok/callback`। `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` দিন।
ভিডিও draft হিসেবে TikTok inbox-এ যায়; app-এর notification থেকে caption দিয়ে নিজে পোস্ট করবেন। ২৪ ঘণ্টায় সর্বোচ্চ ৫টি অপেক্ষমাণ draft। App review লাগে, ব্যক্তিগত ব্যবহারের app অনুমোদন নাও পেতে পারে।

## Research ও Thumbnail
"Research বিষয়" দিলে Wikipedia থেকে তথ্য নিয়ে script লেখা হয় এবং সূত্রের লিংক যুক্ত হয়। তথ্য নিজে যাচাই করুন।
Thumbnail-এর AI background-এর জন্য `IMAGE_API_KEY`, `IMAGE_MODEL` (প্রয়োজনে `IMAGE_BASE_URL`) দিন; এতে খরচ হতে পারে।

## AI provider ও রিপোর্ট
Dashboard থেকে একাধিক OpenAI-compatible provider যোগ করা যায় (`SECRET_KEY` ৩২+ অক্ষর লাগবে)। ডিফল্টটি ব্যর্থ হলে পরেরটি চেষ্টা করে, তাতে সেটির খরচ হতে পারে। রিপোর্টে শুধু এই app-এর হিসাব আছে, platform-এর views/likes নয়।

## Storage (ঐচ্ছিক)
`S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` দিন (Cloudflare R2 ইত্যাদি)। ডাউনলোড লিংক ১ ঘণ্টা চলে। ফাইলের তালিকা ও মোছা storage provider-এর dashboard থেকে করুন।

## Workflow ও Analytics
Workflow পেজে agent বেছে সংরক্ষণ করুন, তারপর নতুন কাজে সেটি বাছুন। YouTube analytics-এর জন্য `YOUTUBE_API_KEY` লাগে (private ভিডিওর তথ্য আসে না)। TikTok analytics নেই।

## সমস্যা হলে
- **Build failed:** Logs-এর শেষ অংশ দেখুন, `requirements.txt` repo-র মূল ফোল্ডারে আছে কিনা দেখুন।
- **`No module named app`:** `app/` ফোল্ডার মূল ফোল্ডারে নেই, ধাপ ৩ দেখুন।
- **লগইন হয় না:** `ADMIN_PASSWORD` কমপক্ষে ৮ অক্ষর কিনা দেখুন।
- **AI HTTP 401 / 404:** key, অথবা model ও base URL ভুল।
- **`processing`-এ আটকে:** Worker-এর Logs ও দুই জায়গার `DATABASE_URL` মিলিয়ে দেখুন।
- **`publish_unknown`:** আবার পোস্টের আগে Page/Channel দেখুন।

## এখনো নেই
AI ভিডিও ফুটেজ, TikTok analytics, storage ফাইল ব্যবস্থাপনা, password hashing, `docker-compose.yml` ও LICENSE।
