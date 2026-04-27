# 📘 دليل تشغيل MDXB Membership الكامل

نظام إدارة عضوية رابطة المريخ بدبي والإمارات الشمالية — من الصفر للإنتاج.

```
┌──────────────────────────────────────────────────────────────┐
│              المعمارية العامة (High-level)                    │
│                                                              │
│   ┌──────────┐         ┌──────────┐         ┌──────────┐    │
│   │ متصفح    │         │ موبايل   │         │ Stripe   │    │
│   │ (الإدارة)│         │ (Expo)   │         │ Webhooks │    │
│   └────┬─────┘         └────┬─────┘         └────┬─────┘    │
│        │                    │                    │           │
│        └────────┬───────────┴──────────┬─────────┘           │
│                 ▼                      ▼                     │
│        ┌────────────────────────────────────────┐            │
│        │       Nginx (HTTPS, SSL, static)       │            │
│        └────────────┬───────────────────────────┘            │
│                     │                                        │
│         ┌───────────┴────────────┐                           │
│         ▼                        ▼                           │
│   ┌──────────┐            ┌──────────┐                       │
│   │ Gunicorn │            │ Celery   │                       │
│   │ Django   │            │ + Beat   │                       │
│   └────┬─────┘            └─────┬────┘                       │
│        │                        │                            │
│        └────────┬───────────────┘                            │
│                 ▼                                            │
│       ┌─────────────────┐    ┌────────┐    ┌──────────┐     │
│       │ PostgreSQL 15   │    │ Redis  │    │ SMTP     │     │
│       │ (DB + media)    │    │ (queue)│    │ (إيميل) │     │
│       └─────────────────┘    └────────┘    └──────────┘     │
└──────────────────────────────────────────────────────────────┘
```

---

## فهرس المحتويات

1. [المتطلبات قبل البدء](#1-المتطلبات-قبل-البدء)
2. [التشغيل المحلي للتطوير](#2-التشغيل-المحلي-للتطوير)
3. [ضبط Stripe](#3-ضبط-stripe)
4. [ضبط البريد الإلكتروني (SMTP)](#4-ضبط-البريد-الإلكتروني)
5. [النشر على خادم Debian 12](#5-النشر-على-خادم-debian-12)
6. [تشغيل تطبيق الموبايل](#6-تشغيل-تطبيق-الموبايل)
7. [الصيانة اليومية](#7-الصيانة-اليومية)
8. [استكشاف الأخطاء](#8-استكشاف-الأخطاء)
9. [دورة العمل اليومية للإدارة](#9-دورة-العمل-اليومية-للإدارة)

---

## 1. المتطلبات قبل البدء

### حسابات يجب فتحها (مجاناً أو منخفضة التكلفة):

| الخدمة | الاستخدام | التكلفة |
|---|---|---|
| **Stripe** | استلام الدفعات بالبطاقة | ٢٫٩٪ + 1.00 AED لكل معاملة |
| **بريد SMTP** (Gmail / Zoho / SendGrid) | إيميلات النظام | مجاني للحجم البسيط |
| **خادم Linux** (DigitalOcean / Hetzner / AWS) | استضافة التطبيق | ~$6-12 شهرياً |
| **اسم نطاق** (Domain) | `membership.almerrikh-uae.com` | ~$10 سنوياً |
| **Apple Developer + Google Play** (اختياري) | نشر الموبايل | $99 + $25 |
| **Sentry** (اختياري) | تتبع الأخطاء | Free tier كافٍ |

### بيانات تحتاجها قبل أي خطوة:

```
☐ اسم النطاق المُسجَّل (مثل: membership.almerrikh-uae.com)
☐ بريد إلكتروني للنظام (مثل: noreply@almerrikh-uae.com)
☐ بريد إلكتروني للإدارة (لتلقي الإشعارات)
☐ حساب Stripe مفعّل (مع KYC)
☐ خادم Linux نظيف (Debian 12 موصى به)
```

---

## 2. التشغيل المحلي للتطوير

أسرع طريقة لتجربة النظام على حاسوبك.

### المتطلبات:
- Python 3.10+
- (اختياري) PostgreSQL، أو استخدم SQLite للتطوير

### الخطوات:

```bash
# 1. كلون المشروع
cd ~/Projects
git clone <repo-url> mdxb-membership
cd mdxb-membership/mdxb_membership

# 2. بيئة افتراضية + التبعيات
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. ملف .env للتطوير
cp .env.example .env
```

افتح `.env` وعدّل القيم الدنيا للتطوير المحلي:

```ini
DEBUG=True
SECRET_KEY=dev-secret-not-for-production
ALLOWED_HOSTS=localhost,127.0.0.1

# للتطوير: استخدم SQLite (لا تحتاج PostgreSQL)
DB_ENGINE=sqlite

# Stripe في وضع الاختبار
STRIPE_PUBLIC_KEY=pk_test_xxxxxxxxxxxxxxx
STRIPE_SECRET_KEY=sk_test_xxxxxxxxxxxxxxx
STRIPE_WEBHOOK_SECRET=whsec_xxxxxxxxxxxxx
STRIPE_MONTHLY_PRICE_ID=price_xxxxxxxxxxx

# الإيميل: للتطوير اطبعها في الكونسول
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend

SITE_URL=http://localhost:8000
```

```bash
# 4. ترحيل قاعدة البيانات
python manage.py migrate

# 5. أنشئ مستخدم admin
python manage.py createsuperuser
# أدخل: email, password

# 6. (اختياري) بيانات تجريبية
python manage.py seed_demo

# 7. شغّل السيرفر
python manage.py runserver
```

افتح: **http://localhost:8000/ar/admin/** ← لوحة الإدارة
ثم: **http://localhost:8000/ar/admin/reports/** ← لوحة التقارير الجديدة

### تشغيل Celery محلياً (للإيميل والتذكيرات):

في طرفيتين منفصلتين:
```bash
# Worker
celery -A config worker -l info

# Beat (للمهام المجدولة)
celery -A config beat -l info
```

---

## 3. ضبط Stripe

Stripe هو بوابة الدفع. اتبع هذه الخطوات بالترتيب:

### 3.1. إنشاء حساب Stripe

1. افتح **https://dashboard.stripe.com/register**
2. أكمل بيانات الجمعية + KYC (وثائق رسمية للجمعية)
3. اختر **AED** عملة افتراضية

### 3.2. الحصول على المفاتيح

في **Developers → API keys**:

| المفتاح | لـ | يُلصق في |
|---|---|---|
| `pk_test_...` (Publishable) | اختبار | `STRIPE_PUBLIC_KEY` |
| `sk_test_...` (Secret) | اختبار | `STRIPE_SECRET_KEY` |
| `pk_live_...` (Publishable) | الإنتاج | `STRIPE_PUBLIC_KEY` |
| `sk_live_...` (Secret) | الإنتاج | `STRIPE_SECRET_KEY` |

> ⚠️ ابدأ دائماً بـ **test mode** ولا تنتقل للـ live إلا بعد التأكد من كل التدفّقات.

### 3.3. إنشاء سعر شهري متكرر

في **Products → Add product**:
- **Name**: `MDXB Monthly Membership`
- **Description**: `رسوم العضوية الشهرية - رابطة المريخ بدبي`
- **Pricing**:
  - Type: **Recurring**
  - Price: **25.00 AED**
  - Billing period: **Monthly**

اضغط **Save**، ثم انسخ الـ **Price ID** (يبدأ بـ `price_`).
ضعه في `.env`:
```ini
STRIPE_MONTHLY_PRICE_ID=price_1xxxxxxxxxxxxxxx
```

### 3.4. ضبط الـ Webhook

في **Developers → Webhooks → Add endpoint**:

- **Endpoint URL**: `https://membership.almerrikh-uae.com/payments/webhook/stripe/`
- **Events to send**:
  - ✅ `checkout.session.completed`
  - ✅ `invoice.paid`
  - ✅ `invoice.payment_failed`
  - ✅ `customer.subscription.created`
  - ✅ `customer.subscription.updated`
  - ✅ `customer.subscription.deleted`

اضغط **Add endpoint**، ثم اضغط على الـ webpoint الذي أنشأته وانسخ:
```
Signing secret: whsec_xxxxxxxxxxxxxxxxxx
```

ضعه في `.env`:
```ini
STRIPE_WEBHOOK_SECRET=whsec_xxxxxxxxxxxxxxxxxx
```

### 3.5. اختبار محلي للـ webhook

```bash
# ثبّت Stripe CLI
brew install stripe/stripe-cli/stripe   # macOS
# أو حمّل من: https://github.com/stripe/stripe-cli/releases

# سجّل دخول
stripe login

# مرّر الـ webhooks للسيرفر المحلي
stripe listen --forward-to localhost:8000/payments/webhook/stripe/

# في طرفية أخرى - بطّل webhook بسيط
stripe trigger checkout.session.completed
```

### 3.6. الانتقال للإنتاج (Live)

عندما تكون جاهزاً للحقيقي:
1. في Stripe Dashboard، بدّل من **Test mode** إلى **Live mode** (مفتاح أعلى يمين)
2. كرّر الخطوات 3.2 → 3.4 لكن مع المفاتيح والإندبوينت الحقيقية
3. حدّث `.env` على الخادم بالمفاتيح الحقيقية
4. أعد تشغيل: `sudo systemctl restart mdxb-gunicorn`

---

## 4. ضبط البريد الإلكتروني

### الخيار 1: Gmail (الأسهل، حتى ٥٠٠ إيميل/يوم)

1. **فعّل التحقق بخطوتين** على حساب Gmail
2. اذهب إلى: **https://myaccount.google.com/apppasswords**
3. أنشئ **App password** باسم "MDXB"
4. انسخ كلمة السر (16 حرفاً) — لا تُعرض ثانية!

في `.env`:
```ini
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=membership@gmail.com
EMAIL_HOST_PASSWORD=xxxx-xxxx-xxxx-xxxx     # الـ 16 حرف
DEFAULT_FROM_EMAIL=رابطة المريخ <membership@gmail.com>
```

### الخيار 2: SendGrid (للحجم الكبير)

1. سجّل في **https://sendgrid.com** (free: 100/يوم)
2. **Settings → API Keys → Create API Key** (Full Access)
3. **Settings → Sender Authentication** ← أضف نطاقك

```ini
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=SG.xxxxxxxxxxxxxxxxxx
DEFAULT_FROM_EMAIL=noreply@almerrikh-uae.com
```

### الخيار 3: Zoho Mail (للنطاقات الخاصة، 5GB مجاني)

1. سجّل في **https://www.zoho.com/mail/**
2. اربط نطاقك (DNS records: MX + SPF + DKIM)
3. أنشئ صندوق `noreply@almerrikh-uae.com`

```ini
EMAIL_HOST=smtp.zoho.com
EMAIL_PORT=465
EMAIL_USE_SSL=True
EMAIL_HOST_USER=noreply@almerrikh-uae.com
EMAIL_HOST_PASSWORD=xxxxxxxxxxxxxx
DEFAULT_FROM_EMAIL=رابطة المريخ <noreply@almerrikh-uae.com>
```

### اختبار الإيميل:

```bash
python manage.py shell
>>> from django.core.mail import send_mail
>>> send_mail('اختبار', 'هذا اختبار', None, ['your-email@example.com'])
1   # ← يعني نجح الإرسال
```

---

## 5. النشر على خادم Debian 12

دليل كامل لخادم إنتاجي حقيقي.

### 5.1. متطلبات الخادم

| المواصفات | الحد الأدنى | موصى به |
|---|---|---|
| RAM | 1 GB | 2 GB |
| CPU | 1 vCPU | 2 vCPU |
| القرص | 20 GB SSD | 40 GB SSD |
| التوزيعة | Debian 12 | Debian 12 |

أمثلة على المزوّدين:
- **Hetzner Cloud** — €5/شهر (أوروبا، رخيص جداً)
- **DigitalOcean** — $6/شهر
- **Vultr** — $6/شهر
- **AWS Lightsail** — $5/شهر

### 5.2. التحضير الأولي للخادم

من جهازك المحلي:

```bash
# اتصل بالخادم كـ root
ssh root@your-server-ip

# حدّث النظام
apt update && apt upgrade -y

# اضبط التوقيت
timedatectl set-timezone Asia/Dubai

# أنشئ مستخدم إدارة (بدلاً من root)
adduser admin
usermod -aG sudo admin

# انسخ مفتاحك SSH للمستخدم الجديد
mkdir -p /home/admin/.ssh
cp ~/.ssh/authorized_keys /home/admin/.ssh/
chown -R admin:admin /home/admin/.ssh
chmod 700 /home/admin/.ssh
chmod 600 /home/admin/.ssh/authorized_keys

# أوقف دخول root وكلمة السر
sed -i 's/^#*PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
sed -i 's/^#*PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
systemctl restart ssh

# الجدار الناري
apt install -y ufw
ufw allow OpenSSH
ufw allow 'WWW Full'
ufw --force enable
```

### 5.3. ربط النطاق

في لوحة تحكم نطاقك (Cloudflare / Namecheap / GoDaddy):

| النوع | الاسم | القيمة |
|---|---|---|
| `A` | `membership` | `your-server-ip` |
| `A` | `www.membership` | `your-server-ip` |

انتظر 5-30 دقيقة للانتشار، ثم تحقق:
```bash
dig membership.almerrikh-uae.com +short
# يجب أن يُرجع IP الخادم
```

### 5.4. تشغيل سكربت التثبيت التلقائي

من جهازك المحلي، انسخ المشروع للخادم:

```bash
# الطريقة 1: عبر Git
ssh admin@your-server-ip "sudo mkdir -p /opt/mdxb-membership && sudo chown $USER /opt/mdxb-membership"
ssh admin@your-server-ip
cd /opt/mdxb-membership
git clone <your-repo-url> .

# الطريقة 2: عبر rsync (لو ما عندك repo بعد)
rsync -avz --exclude 'venv' --exclude '__pycache__' --exclude '.env' \
  ./mdxb_membership/ admin@your-server-ip:/opt/mdxb-membership/
```

شغّل سكربت التثبيت:
```bash
ssh admin@your-server-ip
cd /opt/mdxb-membership
sudo bash deployment/install.sh
```

السكربت يقوم تلقائياً بـ:
1. ✅ تثبيت Python + PostgreSQL + Redis + Nginx + Certbot
2. ✅ إنشاء مستخدم النظام `mdxb`
3. ✅ إنشاء قاعدة بيانات PostgreSQL مع كلمة سر عشوائية
4. ✅ إعداد virtualenv + تثبيت كل المتطلبات
5. ✅ نسخ `.env.example → .env` ووضع `SECRET_KEY` وكلمة سر DB
6. ✅ تشغيل migrations + collectstatic + compilemessages
7. ✅ تثبيت systemd services لـ Gunicorn + Celery worker + Celery beat
8. ✅ إعداد Nginx
9. ✅ الحصول على شهادة SSL من Let's Encrypt

### 5.5. إكمال إعدادات .env على الخادم

```bash
sudo nano /opt/mdxb-membership/.env
```

أكمل الحقول الناقصة (Stripe + Email):

```ini
# الإنتاج
DEBUG=False
ALLOWED_HOSTS=membership.almerrikh-uae.com,www.membership.almerrikh-uae.com
SITE_URL=https://membership.almerrikh-uae.com

# Stripe (Live)
STRIPE_PUBLIC_KEY=pk_live_xxx
STRIPE_SECRET_KEY=sk_live_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx
STRIPE_MONTHLY_PRICE_ID=price_xxx

# البريد
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=membership@almerrikh-uae.com
EMAIL_HOST_PASSWORD=app-password-here
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=رابطة المريخ <membership@almerrikh-uae.com>
```

أعد تشغيل الخدمات:

```bash
sudo systemctl restart mdxb-gunicorn
sudo systemctl restart mdxb-celery-worker
sudo systemctl restart mdxb-celery-beat
```

### 5.6. أنشئ مستخدم admin أول

```bash
cd /opt/mdxb-membership
sudo -u mdxb venv/bin/python manage.py createsuperuser
```

افتح المتصفح على:
**https://membership.almerrikh-uae.com/ar/admin/**

### 5.7. التحقق من كل شيء يعمل

```bash
# الخدمات
sudo systemctl status mdxb-gunicorn
sudo systemctl status mdxb-celery-worker
sudo systemctl status mdxb-celery-beat
sudo systemctl status nginx
sudo systemctl status postgresql
sudo systemctl status redis-server

# اللوغات الحية
sudo journalctl -u mdxb-gunicorn -f
sudo tail -f /var/log/mdxb/error.log
sudo tail -f /var/log/nginx/error.log
```

---

## 6. تشغيل تطبيق الموبايل

### 6.1. التطوير (Expo Go)

```bash
cd mobile
npm install
npx expo start
```

افتح **Expo Go** على هاتفك ← امسح الـ QR.

> 💡 لاختبار محلي: في `app.json` غيّر `extra.apiUrl` إلى:
> ```json
> "apiUrl": "http://192.168.1.X:8000/api/v1"
> ```
> (استبدل `X` بـ IP حاسوبك على الشبكة)

### 6.2. الإنتاج (EAS Build)

```bash
# تثبيت EAS
npm install -g eas-cli
eas login

# تهيئة (مرة واحدة)
cd mobile
eas init

# أنشئ ملف eas.json
cat > eas.json <<'EOF'
{
  "cli": { "version": ">= 5.0.0" },
  "build": {
    "production": {
      "autoIncrement": true,
      "android": { "buildType": "app-bundle" },
      "ios": { "buildConfiguration": "Release" }
    },
    "preview": {
      "distribution": "internal",
      "android": { "buildType": "apk" }
    }
  }
}
EOF

# بناء Android
eas build -p android --profile production

# بناء iOS (يتطلب Apple Developer)
eas build -p ios --profile production
```

### 6.3. النشر للمتاجر

```bash
# بعد البناء يعطيك EAS رابط الـ .aab أو .ipa
# Android
eas submit -p android --latest

# iOS
eas submit -p ios --latest
```

---

## 7. الصيانة اليومية

### 7.1. النسخ الاحتياطي اليومي

أضف لـ crontab على الخادم:

```bash
sudo crontab -e
```

أضف:
```cron
# نسخ احتياطي يومي 3 صباحاً
0 3 * * * /usr/bin/pg_dump -U mdxb_user mdxb_membership | gzip > /var/backups/mdxb-$(date +\%Y\%m\%d).sql.gz

# نسخ media (الوثائق والبطاقات) أسبوعياً
0 4 * * 0 tar czf /var/backups/mdxb-media-$(date +\%Y\%m\%d).tar.gz /opt/mdxb-membership/media/

# حذف نسخ أقدم من 30 يوم
0 5 * * * find /var/backups/ -name "mdxb-*" -mtime +30 -delete
```

> 🔒 **مهم**: أرسل النسخ لـ S3 أو Backblaze B2 خارج الخادم!

### 7.2. تحديث الكود

```bash
cd /opt/mdxb-membership
sudo -u mdxb git pull origin main
sudo -u mdxb venv/bin/pip install -r requirements.txt
sudo -u mdxb venv/bin/python manage.py migrate --noinput
sudo -u mdxb venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart mdxb-gunicorn mdxb-celery-worker mdxb-celery-beat
```

### 7.3. مراقبة الأداء

```bash
# استخدام الذاكرة
free -h

# استخدام القرص
df -h

# الاتصالات النشطة
ss -tan | grep :443 | wc -l

# اللوغات اليوم
sudo journalctl -u mdxb-gunicorn --since today
```

### 7.4. تجديد شهادة SSL

تلقائي عبر certbot، لكن للتأكد:
```bash
sudo certbot renew --dry-run
```

---

## 8. استكشاف الأخطاء

### المشكلة: الموقع لا يفتح

```bash
# 1. تحقق من Nginx
sudo nginx -t
sudo systemctl status nginx

# 2. تحقق من Gunicorn
sudo systemctl status mdxb-gunicorn
sudo tail -100 /var/log/mdxb/error.log

# 3. تحقق من الجدار الناري
sudo ufw status
```

### المشكلة: الإيميلات لا تُرسل

```bash
# 1. اختبر الـ SMTP يدوياً
sudo -u mdxb /opt/mdxb-membership/venv/bin/python /opt/mdxb-membership/manage.py shell
>>> from django.core.mail import send_mail
>>> send_mail('test', 'body', None, ['you@example.com'])

# 2. اختبر Celery
sudo systemctl status mdxb-celery-worker
sudo journalctl -u mdxb-celery-worker -n 50
```

### المشكلة: Stripe webhooks لا تصل

```bash
# 1. تحقق من اللوغ
sudo tail -f /var/log/mdxb/error.log

# 2. في Stripe Dashboard → Webhooks → سجلّ الأحداث
#    لو رأيت 4xx/5xx، انقر للتفاصيل

# 3. اختبر الإندبوينت يدوياً
curl -X POST https://membership.almerrikh-uae.com/payments/webhook/stripe/
# يجب أن يُرجع 400 Bad Request (لأنه لا يوجد signature)
```

### المشكلة: الذاكرة ممتلئة

```bash
# قلّل عدد Gunicorn workers
sudo nano /etc/systemd/system/mdxb-gunicorn.service
# غيّر --workers 4 إلى --workers 2
sudo systemctl daemon-reload
sudo systemctl restart mdxb-gunicorn
```

---

## 9. دورة العمل اليومية للإدارة

### 9.1. مسؤول العضويات (الأمين العام)

كل يوم:
1. افتح `/ar/admin/reports/` ← لوحة المعلومات
2. تحقق من **طلبات قيد المراجعة**
3. لكل طلب:
   - اضغط على اسم العضو
   - راجع المستندات المرفقة (٥/٥)
   - اضغط **موافقة** أو **رفض** (مع كتابة السبب)
4. النظام يُرسل إيميل تلقائي + يولّد بطاقة العضوية

### 9.2. المسؤول المالي

كل يوم:
1. افتح `/ar/admin/reports/cash-queue/`
2. راجع طلبات الدفع النقدي المُعلَّقة
3. اضغط ✓ موافقة بعد التأكد من استلام النقد
4. النظام يحدّث الفاتورة + يفعّل البطاقة لو هذه أول دفعة

نهاية الشهر:
1. افتح `/ar/admin/reports/accounting/?year=2026`
2. صدّر **Excel** للمحاسبة
3. تحقق من نسبة التحصيل (هدف: >85%)

### 9.3. المسؤول التنفيذي

أسبوعياً:
- `/ar/admin/reports/overdue/` ← قائمة المتأخرين، يمكن إرسال SMS/WhatsApp يدوياً
- `/ar/admin/reports/revenue/?months=12` ← اتجاه الإيرادات

شهرياً:
- صدّر تقرير الأعضاء للحفظ
- صدّر تقرير الإيرادات للجمعية العمومية

### 9.4. تذكيرات تلقائية موجودة في النظام:

| المهمة | متى | الـ task |
|---|---|---|
| إيميل ترحيب بعد التسجيل | فور رفع المستندات | `send_submission_received_email` |
| إيميل قبول/رفض | فور قرار الإدارة | `send_approval_email` / `send_rejection_email` |
| تذكير بدفع شهري | يوم ٢٥ من كل شهر | `send_payment_reminders` |
| تذكير قبل تجديد البطاقة | قبل ٣٠ يوم من الانتهاء | `send_renewal_reminders` |
| إصدار فواتير الشهر الجديد | يوم ١ من كل شهر | `generate_monthly_invoices` |

تُدار من **Celery Beat** على الخادم.

---

## 10. قائمة التحقق النهائية قبل الإطلاق ✅

```
البنية التحتية:
☐ النطاق يشير لخادم الإنتاج (DNS A record)
☐ شهادة SSL مفعّلة (https يعمل)
☐ Nginx + Gunicorn + Celery worker + Celery beat كلها running
☐ النسخ الاحتياطي اليومي مفعّل
☐ Sentry مربوط (لتتبع الأخطاء)

Stripe:
☐ المفاتيح الـ live مكتوبة في .env
☐ Webhook نقطة النهاية مضبوطة وتعمل
☐ السعر الشهري price_xxx مكتوب
☐ تجربة دفعة فعلية ناجحة

البريد:
☐ SPF + DKIM + DMARC مضبوطة على نطاقك
☐ DEFAULT_FROM_EMAIL لا يدخل للسبام
☐ تجربة استلام كل أنواع الإيميلات (ترحيب، قبول، رفض، تذكير، فاتورة)

الأمان:
☐ DEBUG=False في .env
☐ SECRET_KEY عشوائي وقوي (>50 حرف)
☐ ALLOWED_HOSTS محدودة بالنطاق
☐ كلمة سر مستخدم admin قوية + 2FA
☐ ssh للخادم: PasswordAuth=No, RootLogin=No

الإدارة:
☐ مستخدم admin أساسي مُنشأ
☐ مجموعات Django مضبوطة (Members Officer, Financial Officer)
☐ دليل المستخدم للموظفين موزّع
☐ خطة طوارئ مكتوبة (من يصلح ماذا؟)
```

---

## ملاحظات أخيرة

- **لا تشارك ملف `.env` مع أحد**، ولا ترفعه على Git.
- **اختبر دائماً في Stripe Test mode أولاً** قبل تفعيل live.
- **النسخ الاحتياطية خارج الخادم** (S3 / Backblaze) ضرورية - الخادم قد ينهار.
- **راقب لوحة التقارير يومياً** خصوصاً موافقات الكاش وطلبات الانضمام.

للمساعدة الفنية: ضع تذكرة على المستودع أو راسل المطوّر.

---

**النظام جاهز لخدمة آلاف الأعضاء. بالتوفيق! 🌟**
