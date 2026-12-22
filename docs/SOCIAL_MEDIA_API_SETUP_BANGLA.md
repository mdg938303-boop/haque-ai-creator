# Social media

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

