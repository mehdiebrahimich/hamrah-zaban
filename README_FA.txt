# همراه زبان — پروژه اندرویدی

این پروژه نسخه موبایلی پلنر زبان است که با Python و Kivy ساخته شده است.

## امکانات
- داشبورد و آمار روزانه
- برنامه‌ریزی فعالیت‌ها و علامت‌گذاری انجام‌شده
- دفتر واژگان همراه با مرور فاصله‌دار ساده (سخت/خوب/آسان)
- هدف‌گذاری و ثبت میزان پیشرفت
- تایمر تمرکز ۲۵ دقیقه‌ای و ثبت جلسه مطالعه
- ذخیره خودکار اطلاعات در SQLite
- تاریخ شمسی در سربرگ (با jdatetime)

## نکته درباره فارسی
برنامه از `arabic-reshaper` و `python-bidi` برای شکل‌دهی و ترتیب حروف فارسی استفاده می‌کند. در صورت نیاز می‌توان فایل فونت فارسی TTF را در پوشه پروژه قرار داد و نام آن را در رابط کاربری تنظیم کرد. نمایش دقیق فونت به دستگاه اندرویدی نیز وابسته است.

## اجرای آزمایشی روی کامپیوتر
Python 3.11 یا 3.12 توصیه می‌شود.
```bash
python -m pip install kivy jdatetime arabic-reshaper python-bidi
python main.py
```

## ساخت APK
Buildozer معمولاً روی Linux یا WSL2 (Ubuntu) استفاده می‌شود؛ ساخت مستقیم APK در PowerShell ویندوز توصیه نمی‌شود.

1. پروژه را در Ubuntu/WSL2 باز کن.
2. ابزارهای پایه را نصب کن:
```bash
sudo apt update
sudo apt install -y python3-pip python3-venv git zip unzip openjdk-17-jdk \
  build-essential autoconf libtool pkg-config zlib1g-dev libncurses5-dev \
  libncursesw5-dev libtinfo6 cmake libffi-dev libssl-dev
```
3. در پوشه پروژه:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install buildozer cython==0.29.36
buildozer android debug
```
4. در اجرای اول، Buildozer ابزارهای Android SDK/NDK را دریافت می‌کند؛ اینترنت و فضای دیسک کافی لازم است.
5. فایل APK در پوشه `bin/` ساخته می‌شود. آن را به گوشی منتقل و نصب کن.

## نکته مهم
- این پروژه APK آماده و امضاشده برای انتشار نیست؛ سورس قابل ساخت است.
- برای نصب آزمایشی، از APK نوع debug استفاده کن و اجازه نصب از منبع موردنظر را در اندروید فعال کن.
- اطلاعات برنامه داخل فضای خصوصی اپلیکیشن ذخیره می‌شود. با حذف اپ ممکن است داده‌های محلی نیز حذف شوند؛ از پوشه داده‌ها نسخه پشتیبان بگیر.
- تقویم شمسی فعلاً در سربرگ نمایش داده می‌شود؛ تاریخ ورودی برنامه‌ریزی در این نسخه میلادی است.
