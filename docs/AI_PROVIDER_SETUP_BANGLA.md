# AI provider, কণ্ঠ ও ছবি

## AI provider
`AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL` (OpenAI-compatible) দিন। খরচ/ফ্রি সীমা provider-এর উপর নির্ভর করে।

## কণ্ঠ
`TTS_API_KEY`, `TTS_MODEL`, `TTS_VOICE` (প্রয়োজনে `TTS_BASE_URL`) দিন। Provider বাংলা সমর্থন করে কিনা দেখে নিন। কণ্ঠটি AI-এর, দর্শককে জানান।

## Research ও Thumbnail
"Research বিষয়" দিলে Wikipedia থেকে তথ্য নিয়ে script লেখা হয় এবং সূত্রের লিংক যুক্ত হয়। তথ্য নিজে যাচাই করুন।
Thumbnail-এর AI background-এর জন্য `IMAGE_API_KEY`, `IMAGE_MODEL` (প্রয়োজনে `IMAGE_BASE_URL`) দিন; এতে খরচ হতে পারে।

## AI provider ও রিপোর্ট
Dashboard থেকে একাধিক OpenAI-compatible provider যোগ করা যায় (`SECRET_KEY` ৩২+ অক্ষর লাগবে)। ডিফল্টটি ব্যর্থ হলে পরেরটি চেষ্টা করে, তাতে সেটির খরচ হতে পারে। রিপোর্টে শুধু এই app-এর হিসাব আছে, platform-এর views/likes নয়।

