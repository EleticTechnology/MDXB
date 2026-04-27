# MDXB Membership — Mobile App

تطبيق الموبايل الرسمي لرابطة المريخ بدبي والإمارات الشمالية. مبني بـ
**Expo (React Native) + TypeScript** ومتصل بـ REST API الخاص بـ Django backend.

## البنية

```
mobile/
├── App.tsx                        # نقطة الدخول
├── app.json                       # إعدادات Expo
├── babel.config.js                # + module-resolver للـ @/
├── tsconfig.json
└── src/
    ├── assets/                    # أيقونات / Splash
    ├── components/                # Button, Input, Card, Header, ...
    ├── context/                   # AuthContext, LocaleContext
    ├── navigation/                # RootNavigator + MainTabs
    ├── screens/
    │   ├── auth/                  # Splash, Login, Register, Upload, Status
    │   └── member/                # Dashboard, Card, Invoices, Subscription, Profile
    ├── services/                  # api (axios+JWT), auth, member, tokenStore
    ├── theme/                     # colors, typography
    └── utils/                     # i18n (ar/en), format
```

## التشغيل المحلي

```bash
cd mobile
npm install
npx expo start
```

ثم امسح الـ QR من تطبيق **Expo Go** أو شغّل على Simulator/Emulator.

## ربط الـ Backend

عدّل `app.json`:

```json
"extra": { "apiUrl": "https://membership.almerrikh-uae.com/api/v1" }
```

أثناء التطوير المحلي، استبدلها بـ `http://192.168.x.x:8000/api/v1`
(IP الخاص بحاسوبك على الشبكة).

## التدفّق

1. **Splash** أثناء التحقق من التوكن المخزّن.
2. **Login / Register**: تسجيل عضوية جديدة أو دخول حساب موجود.
3. **UploadDocuments**: عند `status=pending`، رفع 5 وثائق.
4. **ApplicationStatus**: عند `status=review/rejected`.
5. **MainTabs** (للأعضاء المعتمدين):
   - **Dashboard**: ملخّص (بطاقة، فواتير مستحقة، اشتراك)
   - **Invoices**: قائمة + تفاصيل + الدفع (Stripe / كاش)
   - **Profile**: المعلومات + اللغة + خروج
   - **Card**: عرض البطاقة + QR + PDF
   - **Subscription**: تفعيل/إدارة الدفع التلقائي

## الميزات

- **JWT** مع تجديد تلقائي للـ access token.
- **SecureStore** لتخزين التوكن مشفّراً (Keychain / Keystore).
- **ar / en** كامل مع **RTL** تلقائي.
- **Stripe Checkout** عبر `expo-web-browser`.
- **QR Code** للتحقق من البطاقة.
- شاشات حسب حالة العضو ديناميكياً.

## البناء للإنتاج

```bash
eas build -p android --profile production
eas build -p ios --profile production
```
