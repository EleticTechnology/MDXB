/**
 * ترجمة عربي / إنجليزي بسيطة باستخدام i18n-js.
 */
import { I18n } from 'i18n-js';

const translations = {
  ar: {
    // عام
    appName: 'رابطة المريخ بدبي',
    appSubtitle: 'الإمارات الشمالية',
    cancel: 'إلغاء',
    save: 'حفظ',
    next: 'التالي',
    back: 'السابق',
    submit: 'إرسال',
    retry: 'إعادة المحاولة',
    loading: 'جاري التحميل…',
    refresh: 'تحديث',
    logout: 'تسجيل الخروج',
    login: 'تسجيل الدخول',
    register: 'تسجيل عضوية جديدة',
    forgotPassword: 'نسيت كلمة السر',
    email: 'البريد الإلكتروني',
    password: 'كلمة السر',
    confirmPassword: 'تأكيد كلمة السر',
    error: 'خطأ',
    success: 'تمت العملية بنجاح',
    requiredField: 'هذا الحقل مطلوب',
    invalidEmail: 'بريد إلكتروني غير صالح',
    passwordTooShort: 'كلمة السر قصيرة (٨ أحرف على الأقل)',
    passwordsDontMatch: 'كلمتا السر غير متطابقتين',

    // تسجيل
    fullNameAr: 'الاسم الرباعي بالعربية',
    fullNameEn: 'الاسم بالإنجليزية',
    dateOfBirth: 'تاريخ الميلاد',
    address: 'العنوان السكني في الإمارات',
    occupation: 'المهنة',
    phone: 'رقم الهاتف',
    passportNumber: 'رقم الجواز',
    emiratesId: 'رقم الهوية الإماراتية',
    registerSuccess: 'تم تسجيل بياناتك. ارفع المستندات لإكمال العضوية.',
    submitDocuments: 'رفع المستندات',

    // مستندات
    docPhoto: 'صورة شخصية',
    docPassport: 'صورة الجواز',
    docEidFront: 'الهوية - الوجه الأمامي',
    docEidBack: 'الهوية - الوجه الخلفي',
    docResidency: 'صورة الإقامة',
    pickFromGallery: 'اختر من المعرض',
    takePhoto: 'التقط صورة',
    uploaded: 'تم الرفع',
    notUploaded: 'لم يُرفع بعد',

    // حالة الطلب
    statusPending: 'بانتظار رفع المستندات',
    statusReview: 'قيد المراجعة من الإدارة',
    statusApproved: 'موافق عليها',
    statusRejected: 'مرفوضة',

    // Dashboard
    dashboard: 'لوحة العضو',
    welcome: 'مرحباً',
    membershipNumber: 'رقم العضوية',
    activeCard: 'البطاقة الفعّالة',
    cardExpires: 'تنتهي في',
    nextDue: 'المستحق القادم',
    totalDue: 'إجمالي المتأخر',
    noActiveCard: 'لا توجد بطاقة فعّالة',
    noUnpaid: 'لا توجد فواتير مستحقة. شكراً لك!',
    payNow: 'ادفع الآن',
    requestCash: 'طلب دفع نقدي',
    activeSubscription: 'اشتراك تلقائي فعّال',
    startSubscription: 'تفعيل الدفع التلقائي',
    manageSubscription: 'إدارة الاشتراك',
    cancelSubscription: 'إلغاء الاشتراك',

    // البطاقة
    card: 'بطاقة العضوية',
    showQR: 'إظهار رمز QR',
    downloadCard: 'تنزيل البطاقة (PDF)',
    shareCard: 'مشاركة',
    cardFront: 'الوجه الأمامي',
    cardBack: 'الوجه الخلفي',

    // الفواتير
    invoices: 'الفواتير',
    invoiceNumber: 'رقم الفاتورة',
    issueDate: 'تاريخ الإصدار',
    dueDate: 'تاريخ الاستحقاق',
    paidAt: 'تاريخ السداد',
    amount: 'المبلغ',
    paid: 'مدفوعة',
    unpaid: 'غير مدفوعة',
    overdue: 'متأخرة',
    awaitingApproval: 'بانتظار الموافقة',
    invoiceDetails: 'تفاصيل الفاتورة',
    payByCard: 'الدفع بالبطاقة (Stripe)',
    payByCash: 'الدفع نقداً',
    cashNote: 'ملاحظة (اختياري)',
    cashRequestSent: 'تم إرسال طلب الدفع النقدي للمراجعة.',

    // الملف الشخصي
    profile: 'الملف الشخصي',
    settings: 'الإعدادات',
    changeLanguage: 'تغيير اللغة',
    arabic: 'العربية',
    english: 'English',

    // أخطاء
    networkError: 'تعذّر الاتصال بالخادم',
    invalidCredentials: 'البريد أو كلمة السر غير صحيحة',
    sessionExpired: 'انتهت الجلسة، يرجى تسجيل الدخول مجدداً',
  },
  en: {
    appName: 'Al Merrikh Dubai Association',
    appSubtitle: 'Northern Emirates',
    cancel: 'Cancel',
    save: 'Save',
    next: 'Next',
    back: 'Back',
    submit: 'Submit',
    retry: 'Retry',
    loading: 'Loading…',
    refresh: 'Refresh',
    logout: 'Sign out',
    login: 'Sign in',
    register: 'New membership',
    forgotPassword: 'Forgot password',
    email: 'Email',
    password: 'Password',
    confirmPassword: 'Confirm password',
    error: 'Error',
    success: 'Success',
    requiredField: 'This field is required',
    invalidEmail: 'Invalid email',
    passwordTooShort: 'Password too short (min 8 chars)',
    passwordsDontMatch: 'Passwords do not match',

    fullNameAr: 'Full name (Arabic)',
    fullNameEn: 'Full name (English)',
    dateOfBirth: 'Date of birth',
    address: 'UAE residential address',
    occupation: 'Occupation',
    phone: 'Phone number',
    passportNumber: 'Passport number',
    emiratesId: 'Emirates ID',
    registerSuccess: 'Registered. Now upload your documents.',
    submitDocuments: 'Upload documents',

    docPhoto: 'Personal photo',
    docPassport: 'Passport scan',
    docEidFront: 'Emirates ID — front',
    docEidBack: 'Emirates ID — back',
    docResidency: 'Residency visa',
    pickFromGallery: 'Pick from gallery',
    takePhoto: 'Take photo',
    uploaded: 'Uploaded',
    notUploaded: 'Not uploaded',

    statusPending: 'Awaiting documents',
    statusReview: 'Under review',
    statusApproved: 'Approved',
    statusRejected: 'Rejected',

    dashboard: 'Member dashboard',
    welcome: 'Welcome',
    membershipNumber: 'Membership #',
    activeCard: 'Active card',
    cardExpires: 'Expires on',
    nextDue: 'Next payment',
    totalDue: 'Total overdue',
    noActiveCard: 'No active card yet',
    noUnpaid: 'No outstanding invoices. Thanks!',
    payNow: 'Pay now',
    requestCash: 'Request cash payment',
    activeSubscription: 'Auto-pay subscription active',
    startSubscription: 'Enable auto-pay',
    manageSubscription: 'Manage subscription',
    cancelSubscription: 'Cancel subscription',

    card: 'Membership card',
    showQR: 'Show QR code',
    downloadCard: 'Download card (PDF)',
    shareCard: 'Share',
    cardFront: 'Front',
    cardBack: 'Back',

    invoices: 'Invoices',
    invoiceNumber: 'Invoice #',
    issueDate: 'Issued',
    dueDate: 'Due',
    paidAt: 'Paid',
    amount: 'Amount',
    paid: 'Paid',
    unpaid: 'Unpaid',
    overdue: 'Overdue',
    awaitingApproval: 'Awaiting approval',
    invoiceDetails: 'Invoice details',
    payByCard: 'Pay by card (Stripe)',
    payByCash: 'Pay in cash',
    cashNote: 'Note (optional)',
    cashRequestSent: 'Cash payment request submitted for review.',

    profile: 'Profile',
    settings: 'Settings',
    changeLanguage: 'Language',
    arabic: 'العربية',
    english: 'English',

    networkError: 'Could not reach the server',
    invalidCredentials: 'Wrong email or password',
    sessionExpired: 'Session expired, please sign in again',
  },
};

export const i18n = new I18n(translations);
i18n.enableFallback = true;
i18n.defaultLocale = 'ar';
i18n.locale = 'ar';

export type Locale = 'ar' | 'en';

export function setI18nLocale(locale: Locale) {
  i18n.locale = locale;
}

export function t(key: string, options?: object): string {
  return i18n.t(key, options);
}
