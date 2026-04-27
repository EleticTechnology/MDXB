"""
Members app — core models.

Includes:
- User: custom user (login by email).
- Member: profile + membership data.
- MembershipDocument: uploaded files (passport, ID, etc.).
- MembershipNumber: lifetime unique number assigned at approval.
- MembershipStatusLog: audit log of approvals/rejections/changes.
"""
import os
import random
import secrets
from datetime import date

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from phonenumber_field.modelfields import PhoneNumberField


# ---------------------------------------------------------------------------
# Custom user manager (email as username)
# ---------------------------------------------------------------------------
class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError(_('البريد الإلكتروني مطلوب'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault('is_staff', False)
        extra.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        if not extra.get('is_staff'):
            raise ValueError('Superuser must have is_staff=True.')
        if not extra.get('is_superuser'):
            raise ValueError('Superuser must have is_superuser=True.')
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    """User model — login via email instead of username."""
    username = None
    email = models.EmailField(_('البريد الإلكتروني'), unique=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = _('مستخدم')
        verbose_name_plural = _('المستخدمون')

    def __str__(self):
        return self.email


# ---------------------------------------------------------------------------
# Member profile
# ---------------------------------------------------------------------------
def member_doc_path(instance, filename):
    """Per-member document folder."""
    return f'members/{instance.member_id}/docs/{filename}'


class Member(models.Model):
    """Membership application + approved member profile."""

    class Status(models.TextChoices):
        PENDING = 'pending', _('قيد المراجعة')
        APPROVED = 'approved', _('مُعتمد')
        REJECTED = 'rejected', _('مرفوض')
        SUSPENDED = 'suspended', _('موقوف')
        EXPIRED = 'expired', _('منتهي')

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='member',
        verbose_name=_('المستخدم'),
    )

    # Personal data (from registration form)
    full_name_ar = models.CharField(_('الاسم بالعربية'), max_length=200)
    full_name_en = models.CharField(_('Full name (EN)'), max_length=200,
                                    blank=True)
    date_of_birth = models.DateField(_('تاريخ الميلاد'))
    address = models.TextField(_('العنوان'))
    occupation = models.CharField(_('الوظيفة'), max_length=150)
    phone = PhoneNumberField(_('الهاتف'))

    # IDs (validated unique)
    passport_number = models.CharField(_('رقم الجواز'), max_length=30,
                                       unique=True)
    emirates_id = models.CharField(
        _('رقم الهوية الإماراتية'), max_length=20, unique=True,
        help_text=_('بصيغة 784-XXXX-XXXXXXX-X'),
    )

    # Status / approval
    status = models.CharField(_('الحالة'), max_length=20,
                              choices=Status.choices,
                              default=Status.PENDING, db_index=True)
    rejection_reason = models.TextField(_('سبب الرفض'), blank=True)

    # Approval metadata
    submitted_at = models.DateTimeField(_('تاريخ التقديم'), auto_now_add=True)
    reviewed_at = models.DateTimeField(_('تاريخ المراجعة'), null=True,
                                       blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='reviewed_members',
        verbose_name=_('بواسطة'),
    )

    # Lifetime unique membership number — assigned only on approval
    membership_number = models.CharField(
        _('رقم العضوية'), max_length=20, unique=True,
        null=True, blank=True, db_index=True,
        help_text=_('MDXB + سنة الميلاد + 7 أرقام عشوائية'),
    )

    # Profile completion / payment readiness
    profile_completed = models.BooleanField(
        _('استكمال البيانات بعد الموافقة'), default=False)
    initial_payment_done = models.BooleanField(
        _('تم دفع الرسوم الأولية'), default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('عضو')
        verbose_name_plural = _('الأعضاء')
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['status', 'submitted_at']),
            models.Index(fields=['membership_number']),
        ]

    def __str__(self):
        return f'{self.full_name_ar} ({self.membership_number or "—"})'

    # ----- Validation -----
    def clean(self):
        super().clean()
        if self.date_of_birth and self.date_of_birth > date.today():
            raise ValidationError({'date_of_birth':
                                   _('تاريخ الميلاد لا يمكن أن يكون في المستقبل')})
        if self.date_of_birth:
            age = (date.today() - self.date_of_birth).days // 365
            if age < 16:
                raise ValidationError({'date_of_birth':
                                       _('يجب أن يكون عمر العضو 16 سنة على الأقل')})

    # ----- Helpers -----
    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month,
                                        self.date_of_birth.day)
        )

    @property
    def is_active_member(self):
        return (self.status == self.Status.APPROVED
                and self.initial_payment_done)

    def has_required_documents(self):
        """All five document types uploaded?"""
        required = {d.value for d in MembershipDocument.DocType}
        uploaded = set(self.documents.values_list('doc_type', flat=True))
        return required.issubset(uploaded)

    # ----- Membership number generator -----
    @classmethod
    def generate_membership_number(cls, birth_year):
        """
        Generate MDXB + 4-digit birth year + 7 random digits.
        Guarantees uniqueness across the table.
        """
        prefix = settings.MEMBERSHIP_PREFIX
        year = str(birth_year)
        # Try up to 10 times — collision probability is ~1 in 10 million
        for _attempt in range(10):
            random_part = ''.join(
                str(secrets.randbelow(10)) for _ in range(7)
            )
            candidate = f'{prefix}{year}{random_part}'
            if not cls.objects.filter(
                membership_number=candidate
            ).exists():
                return candidate
        raise RuntimeError('Could not generate unique membership number')

    @transaction.atomic
    def approve(self, by_user, send_email=True):
        """Approve the membership and assign a lifetime number."""
        if self.status == self.Status.APPROVED and self.membership_number:
            return  # already approved
        if not self.membership_number:
            self.membership_number = self.generate_membership_number(
                self.date_of_birth.year
            )
        self.status = self.Status.APPROVED
        self.reviewed_at = timezone.now()
        self.reviewed_by = by_user
        self.rejection_reason = ''
        self.save()
        MembershipStatusLog.objects.create(
            member=self, action='approved',
            performed_by=by_user, notes='تمت الموافقة وإصدار رقم العضوية',
        )
        if send_email:
            from .tasks import send_approval_email
            send_approval_email.delay(self.id)

    @transaction.atomic
    def reject(self, by_user, reason, send_email=True):
        self.status = self.Status.REJECTED
        self.rejection_reason = reason
        self.reviewed_at = timezone.now()
        self.reviewed_by = by_user
        self.save()
        MembershipStatusLog.objects.create(
            member=self, action='rejected',
            performed_by=by_user, notes=reason,
        )
        if send_email:
            from .tasks import send_rejection_email
            send_rejection_email.delay(self.id)


# ---------------------------------------------------------------------------
# Documents uploaded by the member
# ---------------------------------------------------------------------------
def validate_document_file(f):
    ext = os.path.splitext(f.name)[1].lower()
    if ext not in settings.ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            _('نوع الملف غير مسموح. الأنواع المسموحة: %(types)s') %
            {'types': ', '.join(settings.ALLOWED_DOCUMENT_EXTENSIONS)}
        )
    if f.size > settings.MAX_UPLOAD_SIZE:
        raise ValidationError(
            _('حجم الملف يتجاوز الحد المسموح (%(mb)s ميجابايت)') %
            {'mb': settings.MAX_UPLOAD_SIZE // (1024 * 1024)}
        )


class MembershipDocument(models.Model):
    class DocType(models.TextChoices):
        PHOTO = 'photo', _('صورة شخصية')
        PASSPORT = 'passport', _('الجواز')
        ID_FRONT = 'id_front', _('الهوية - الوجه')
        ID_BACK = 'id_back', _('الهوية - الخلف')
        RESIDENCE = 'residence', _('الإقامة')

    member = models.ForeignKey(
        Member, on_delete=models.CASCADE,
        related_name='documents', verbose_name=_('العضو'),
    )
    doc_type = models.CharField(_('نوع الوثيقة'), max_length=20,
                                choices=DocType.choices)
    file = models.FileField(_('الملف'), upload_to=member_doc_path,
                            validators=[validate_document_file])
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('وثيقة')
        verbose_name_plural = _('الوثائق')
        unique_together = [('member', 'doc_type')]
        ordering = ['doc_type']

    def __str__(self):
        return f'{self.member.full_name_ar} — {self.get_doc_type_display()}'


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------
class MembershipStatusLog(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE,
                               related_name='status_logs')
    action = models.CharField(max_length=50)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('سجل حالة')
        verbose_name_plural = _('سجلات الحالات')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.member_id} — {self.action} @ {self.created_at:%Y-%m-%d}'
