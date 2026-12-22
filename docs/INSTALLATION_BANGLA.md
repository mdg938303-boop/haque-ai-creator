# ইনস্টলেশন

Python 3.12 লাগবে।

```
pip install -r requirements-dev.txt
export ADMIN_PASSWORD=আপনার-পাসওয়ার্ড
uvicorn app.main:app
```
টেস্ট: `python -m pytest`। Android থেকে Render-এ চালাতে deployment গাইড দেখুন।
