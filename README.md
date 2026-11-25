# Kolkata Airport (VECC) NOTAM Monitor ✈️

কলকাতা এয়ারপোর্ট (Netaji Subhash Chandra Bose International Airport, ICAO: **VECC**) এর প্রকাশিত NOTAM (Notice to Airmen) স্বয়ংক্রিয়ভাবে ট্র্যাক এবং নির্দিষ্ট ক্রাইটেরিয়া অনুযায়ী ফিল্টার করে সরাসরি আপনার হোয়াটসঅ্যাপে (WhatsApp) অ্যালার্ট পাঠানোর সম্পূর্ণ **$0 (জিরো ডলার)** ক্লাউড-হোস্টেড অটোমেশন সফটওয়্যার।

---

## 🎯 ফিল্টারিং ক্রাইটেরিয়া (Target Filters)

সিস্টেমটি শুধুমাত্র নিচের ৩টি ক্যাটাগরির সাথে মিলে যাওয়া নতুন NOTAM চিহ্নিত করে অ্যালার্ট পাঠাবে:
1. ⚡ **ইলেকট্রিক্যাল সংক্রান্ত কাজ (Electrical Works):** AGL (Aeronautical Ground Lighting), রানওয়ে লাইটিং (Edge / Centerline / Threshold), PAPI, ALS (Approach Lighting System), পাওয়ার সাপ্লাই, ক্যাবল লেয়িং/মেরামত ইত্যাদি।
2. 🔴 **প্রাইমারি রানওয়ে অনুপলব্ধতা (Primary Runway Unavailable):** রানওয়ে **19L/01R** (অথবা 01R/19L) বন্ধ (CLSD), আনসার্ভিসেবল বা অনুপলব্ধ (NOT AVBL)।
3. 🟠 **সেকেন্ডারি রানওয়ে অনুপলব্ধতা (Secondary Runway Unavailable):** রানওয়ে **19R/01L** (অথবা 01L/19R) বন্ধ (CLSD), আনসার্ভিসেবল বা অনুপলব্ধ (NOT AVBL)।

*অন্যান্য অপ্রাসঙ্গিক সাধারণ NOTAM (যেমন পাখির উপদ্রব, সাধারণ ক্রেন ইত্যাদি) স্বয়ংক্রিয়ভাবে ফিল্টারে বাদ দেওয়া হয়।*

---

## 📱 নোটিফিকেশন অ্যালার্ট ফরম্যাট (UTC + IST দ্বৈত ফরম্যাট)

প্রতিটি অ্যালার্টে **UTC** সময়ের পাশাপাশি লোকাল **ইন্ডিয়ান স্ট্যান্ডার্ড টাইম (IST, UTC+05:30)** প্রদর্শিত হয়:

```text
✈️ *KOLKATA AIRPORT (VECC) NOTAM ALERT*
━━━━━━━━━━━━━━━━━━━━
🔴 PRIMARY RUNWAY (19L/01R) CLOSED
⚡ ELECTRICAL / AGL WORK
━━━━━━━━━━━━━━━━━━━━
🆔 *NOTAM ID:* A0101/26
📍 *Airport:* VECC
🕒 *Valid From:* 2026-11-25 04:00 UTC (25-Nov-2026 09:30 AM IST)
🏁 *Valid To:* 2026-11-25 08:00 UTC (25-Nov-2026 01:30 PM IST)

📋 *Summary:* 
• Primary Runway (19L/01R) is closed or not available.
• Contains electrical/lighting keyword: 'AGL'

📜 *Message Body:*
_RWY 19L/01R CLSD DUE WIP ELECTRICAL CABLE REPAIR FOR AGL LIGHTING._
━━━━━━━━━━━━━━━━━━━━
🤖 _Automated Alert via GitHub Actions_
```

---

## 🔔 মোবাইল অ্যালার্ট পাওয়ার সবচেয়ে সহজ ও ফ্রি উপায় (Zero-Hassle Solution)

CallMeBot একটি শেয়ার্ড ফ্রি সার্ভিস হওয়ায় মাঝেমাঝে অতিরিক্ত ট্রাফিকের কারণে **"API is full"** বা কিউ ফুল হয়ে যায় এবং মেসেজ ব্লক হয়ে যায়। 

তাই আপনাকে কোনো ঝামেলা বা রেজিস্ট্রেশন ছাড়া ফোনে অ্যালার্ট পাওয়ার জন্য **ntfy.sh** সরাসরি বিল্ট-ইন করে দেওয়া হয়েছে:

### অপশন ১: ntfy (কোনো অ্যাকাউন্ট বা ফোন নম্বর ছাড়াই ১ মিনিটে চালু)
1. আপনার ফোনে **ntfy** ফ্রি অ্যাপ ইনস্টল করুন (Google Play Store বা iOS App Store এ পাওয়া যায়) অথবা ফোনের ক্রোম ব্রাউজারে যান:
   👉 **`https://ntfy.sh/vecc_kolkata_notam_alerts`**
2. **Subscribe** বাটনে চাপুন।
3. ব্যাস! আপনার কাজ শেষ। GitHub Actions থেকে যখনই কোনো নতুন NOTAM বের হবে, সাথে সাথে আপনার ফোনে রিংটোন ও পুশ নোটিফিকেশন বেজে উঠবে!

### অপশন ২: WhatsApp (CallMeBot)
CallMeBot স্বাভাবিক হলে আপনি চাইলে GitHub Secrets-এ আপনার `CALLMEBOT_PHONE` এবং `CALLMEBOT_API_KEY` যোগ করে রাখতে পারেন, কোড স্বয়ংক্রিয়ভাবে WhatsApp-এও মেসেজ পাঠিয়ে দেবে।

### অপশন ৩: Telegram
টেলিগ্রাম ব্যবহার করলে `TELEGRAM_BOT_TOKEN` এবং `TELEGRAM_CHAT_ID` দিলেও সরাসরি টেলিগ্রামে মেসেজ চলে আসবে।

---

## 🚀 সেটআপ ও ডিপ্লয়মেন্ট গাইড ($0 Cloud Hosting)

### ধাপ ১: ফ্রি CallMeBot WhatsApp API Key সংগ্রহ করুন
1. আপনার ফোনে সেভ করুন বা সরাসরি WhatsApp এ যোগাযোগ করুন:
   - নম্বর: **`+34 941 86 21 00`** (অথবা CallMeBot এর বর্তমান গেটওয়ে নম্বর)
2. হোয়াটসঅ্যাপে নিচের মেসেজটি পাঠান:
   ```text
   I allow callmebot to send me messages
   ```
3. কয়েক সেকেন্ডের মধ্যে বট আপনাকে একটি মেসেজ ফিরতি দেবে যাতে আপনার ব্যক্তিগত **API Key** থাকবে (যেমন: `123456`).
4. আপনার ফোন নম্বর কান্ট্রি কোড সহ লিখে রাখুন (যেমন ভারতের জন্য: `+919876543210` বা `919876543210`)।

---

### ধাপ ২: GitHub-এ রিপোজিটরি তৈরি ও পুশ করুন
1. [GitHub](https://github.com) এ লগইন করে একটি নতুন রিপোজিটরি তৈরি করুন (Private অথবা Public যেকোনো একটি)।
2. আপনার লোকাল কম্পিউটারে টার্মিনাল খুলে এই ফোল্ডারে গিট ইনিশিয়ালাইজ করে পুশ করুন:
   ```bash
   cd e:\Coding\Antigravity\a.02_NOTAM
   git init
   git add .
   git commit -m "Initial commit of Kolkata NOTAM Monitor"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   git push -u origin main
   ```

---

### ধাপ ৩: GitHub Secrets কনফিগার করুন
GitHub রিপোজিটরিতে গিয়ে:
1. **Settings** ট্যাবে ক্লিক করুন।
2. বাঁপাশের মেনু থেকে **Secrets and variables** > **Actions** এ যান।
3. **New repository secret** বাটনে ক্লিক করে নিচের ২টি সিক্রেট যুক্ত করুন:

| Secret Name | মান (Value) | বিবরণ |
|---|---|---|
| `CALLMEBOT_PHONE` | `+91XXXXXXXXXX` | আপনার হোয়াটসঅ্যাপ নম্বর (কান্ট্রি কোড সহ) |
| `CALLMEBOT_API_KEY` | `123456` | CallMeBot থেকে প্রাপ্ত ফ্রি API Key |

---

### ধাপ ৪: অটোমেশন শুরু ও ম্যানুয়াল টেস্ট
1. GitHub রিপোজিটরির **Actions** ট্যাবে যান।
2. বাঁপাশে **Kolkata (VECC) NOTAM Monitor** দেখতে পাবেন।
3. এটি প্রতি **৩০ মিনিট পর পর** স্বয়ংক্রিয়ভাবে ক্লাউড থেকে রান হবে।
4. সাথে সাথে টেস্ট করতে চাইলে: **Run workflow** ড্রপডাউনে ক্লিক করে **Run workflow** চাপুন।
5. স্ক্রিপ্ট রান হয়ে নতুন কোনো প্রাসঙ্গিক NOTAM থাকলে তৎক্ষণাৎ আপনার হোয়াটসঅ্যাপে অ্যালার্ট মেসেজ চলে আসবে!

---

## 💻 লোকাল মেশিনে টেস্ট করার নিয়ম

```bash
# ডিপেনডেন্সি ইনস্টল করুন
pip install -r requirements.txt

# ইউনিট টেস্ট রান করুন
python -m unittest discover tests

# ডেমো NOTAM দিয়ে ড্রাই-রান টেস্ট করুন
python src/main.py --test-sample --dry-run
```

---

## 🛠 ফাইল আর্কিটেকচার

```
a.02_NOTAM/
├── .github/
│   └── workflows/
│       └── notam_monitor.yml       # প্রতি ৩০ মিনিটের GitHub Actions ক্লাউড ক্রন
├── config/
│   └── keywords.json               # রানওয়ে ও ইলেকট্রিক্যাল ফিল্টারিং রুলস
├── data/
│   └── seen_notams.json            # প্রসেস করা NOTAM-এর হিস্ট্রি (Deduplication)
├── src/
│   ├── fetcher.py                  # VECC NOTAM সংগ্রহকারী মডিউল
│   ├── parser.py                   # ICAO NOTAM ফিল্টারিং ইঞ্জিন
│   ├── notifier.py                 # WhatsApp (CallMeBot) মেসেজ ডিসপ্যাচার
│   └── main.py                     # মূল এক্সিকিউশন ও স্টেট ম্যানেজার
├── tests/
│   └── test_parser.py              # ইউনিট টেস্ট স্যুট
├── .env.example                    # এনভায়রনমেন্ট কনফিগারেশন টেমপ্লেট
├── .gitignore
├── requirements.txt
└── README.md
```
