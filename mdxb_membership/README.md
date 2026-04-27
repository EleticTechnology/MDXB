# MDXB Membership

نظام إدارة عضوية **رابطة المريخ بدبي والإمارات الشمالية** — Al Merrikh
Association (Dubai & Northern Emirates) Membership Platform.

مبني بـ **Django 5 + DRF + PostgreSQL + Stripe + Celery**، ومُصمَّم للنشر
على خادم **Debian 12**.

---

## المزايا الرئيسية

- تسجيل عضوية ذاتي مع رفع 5 وثائق (صورة، جواز، هوية أمام/خلف، إقامة).
- إيميل تلقائي بعد الاستلام.
- مراجعة الإدارة (Approve / Reject) من لوحة Django Admin.
- توليد رقم عضوية فريد مدى الحياة بالصيغة `MDXB{سنة الميلاد}{7 أرقام عشوائية}`.
- منصة دفع: Stripe (فوري) + نقدي (يوافق عليه المسؤول المالي).
- توليد بطاقة العضوية تلقائياً (وجهين، PNG + PDF) وإرسالها بالإيميل.
- لوحة تحكم للعضو (البطاقة، الفواتير، الرسوم المستحقة، الفاتورة القادمة).
- تذكيرات شهرية بالدفع وتذكيرات سنوية بالتجديد عبر Celery Beat.
- REST API كامل (JWT) جاهز لتطبيق موبايل.
- ثنائي اللغة عربي/إنجليزي مع RTL.

---

## بنية المشروع

```
mdxb_membership/
├── config/                    # إعدادات Django
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py / asgi.py
├── members/                   # العضو + التسجيل + المستخدم
├── payments/                  # الفواتير + Stripe + كاش
├── cards/                     # بطاقة العضوية + توليدها
├── api/                       # REST API للموبايل
├── templates/                 # قوالب HTML
├── static/                    # CSS / JS / صور
├── deployment/                # Nginx, systemd, install.sh
├── locale/                    # ترجمات ar/en
├── requirements.txt
├── manage.py
└── .env.example
```

---

## التثبيت السريع (تطوير محلي)

```bash
# 1. كلون المشروع وأنشئ بيئة افتراضية
git clone <repo-url> mdxb-membership
cd mdxb-membership
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. إعدادات .env
cp .env.example .env
# عدّل القيم (DB_PASSWORD, SECRET_KEY, EMAIL_*, STRIPE_*)
# للتطوير المحلي بـ SQLite ضع: DB_ENGINE=sqlite

# 3. ترحيل قاعدة البيانات
python manage.py migrate

# 4. مستخدم admin
python manage.py createsuperuser

# 5. تجميع الملفات الستاتية وترجمات
python manage.py collectstatic --noinput
python manage.py compilemessages

# 6. شغّل السيرفر
python manage.py runserver
# في طرفية ثانية لتشغيل خلفية البريد + التذكيرات:
celery -A config worker -l info
celery -A config beat -l info
```

افتح http://localhost:8000

---

## النشر على Debian 12 الخادم

النص `deployment/install.sh` يقوم بكل شيء تلقائياً:

```bash
# 1. ضع المشروع على الخادم في /opt/mdxb-membership
sudo git clone <repo> /opt/mdxb-membership

# 2. شغّل سكربت التثبيت
cd /opt/mdxb-membership
sudo bash deployment/install.sh
```

السكربت يثبت ويُهيّئ:
- Python 3 + venv + متطلبات المشروع
- PostgreSQL + قاعدة بيانات + مستخدم
- Redis (لـ Celery)
- Nginx مع شهادة Let's Encrypt
- Gunicorn (systemd socket activation)
- Celery worker + Celery beat كخدمات systemd

بعد الانتهاء عدّل `/opt/mdxb-membership/.env` لإضافة بيانات Stripe والإيميل،
ثم: `sudo systemctl restart mdxb-gunicorn`

---

## تدفق العضوية

```
المسجّل الجديد:
  1. POST /register/             ← يملأ البيانات + ينشئ User
  2. POST /register/documents/   ← يرفع 5 وثائق
                                 → email "تم استلام مستنداتك"
                                 → status = pending

الإدارة (في /admin/):
  3. تفتح ملف العضو وتختار:
     • موافقة → توليد membership_number + email موافقة
     • رفض   → حفظ السبب + email رفض

العضو بعد الموافقة:
  4. يدخل /login/ → /dashboard/
  5. يرى فاتورة 25 درهم → يدفع (Stripe أو نقداً)
  6. تصدر البطاقة تلقائياً + email بها

التشغيل الدوري (Celery Beat):
  • أول الشهر:   توليد فواتير شهرية + إيميل تذكير
  • يومياً:        تذكير قبل انتهاء البطاقة (30/14/7/1 يوم)
```

---

## نقاط REST API الرئيسية

| الطريقة | المسار | الوظيفة |
|---|---|---|
| POST | `/api/v1/auth/token/` | تسجيل دخول → JWT |
| POST | `/api/v1/auth/refresh/` | تجديد التوكن |
| POST | `/api/v1/register/` | تسجيل عضو جديد |
| GET  | `/api/v1/me/` | بيانات العضو |
| POST | `/api/v1/me/documents/` | رفع وثيقة |
| GET  | `/api/v1/dashboard/` | ملخص اللوحة |
| GET  | `/api/v1/invoices/` | الفواتير |
| POST | `/api/v1/invoices/{id}/stripe_session/` | إنشاء جلسة دفع |
| POST | `/api/v1/invoices/{id}/cash_request/` | طلب دفع نقدي |
| GET  | `/api/v1/cards/` | بطاقات العضو |
| GET  | `/api/v1/cards/verify/{number}/` | تحقق عام |

---

## رقم العضوية

- صيغة: `MDXB` + `YYYY` (سنة الميلاد) + `XXXXXXX` (7 أرقام عشوائية)
- مثال: `MDXB19851234567`
- يتم توليده **فقط** عند الموافقة، فريد، ويبقى مع العضو مدى الحياة.

---

## بطاقة العضوية

- تصميم بصيغة 1024×640 px (نسبة 5:3 — قريبة من بطاقة CR-80)
- يتم توليد ملفين PNG (وجه/خلف) + ملف PDF يحوي الوجهين
- خلف البطاقة كود QR يفتح صفحة عمومية للتحقق
- الصلاحية: 12 شهراً (قابلة للتعديل في الإعدادات)

> ضع شعار الرابطة في `static/images/logo.png` (الأبعاد المثالية: 200×220px PNG شفاف)
> وخط Amiri في `static/fonts/Amiri-Regular.ttf` و`Amiri-Bold.ttf` (تحميل من
> [Google Fonts](https://fonts.google.com/specimen/Amiri)).

---

## أمان

- JWT للـ API + جلسات + CSRF للويب
- Django-Axes لحماية من brute-force (قفل 5 محاولات/ساعة)
- HTTPS إجباري في الإنتاج (HSTS + secure cookies)
- التحقق من توقيع Stripe webhook
- صلاحيات Admin محصورة بمن لديه `is_staff`
- المسؤول المالي يحتاج إذناً مستقلاً (مجموعة `Financial Officers`)

---

## Roadmap

- [ ] تطبيق موبايل React Native يستهلك الـ REST API
- [ ] دعم WebAuthn / Passkeys
- [ ] تكامل WhatsApp Business API للتذكيرات
- [ ] لوحة تحكم تنفيذية مع تقارير مالية
- [ ] Apple Wallet / Google Wallet pass

---

© 2026 رابطة المريخ بدبي والإمارات الشمالية
