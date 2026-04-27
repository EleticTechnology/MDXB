"""
Cards app — issued membership cards (annual validity).

Each card belongs to a Member. The membership *number* is lifetime —
the card is just an annual artifact (PDF + PNG of front/back).
"""
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta  # noqa
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from members.models import Member


def card_image_path(instance, filename):
    return f'cards/{instance.member.membership_number}/{filename}'


class MembershipCard(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', _('سارية')
        EXPIRED = 'expired', _('منتهية')
        REVOKED = 'revoked', _('ملغاة')

    member = models.ForeignKey(Member, on_delete=models.CASCADE,
                               related_name='cards', verbose_name=_('العضو'))
    serial = models.CharField(_('الرقم التسلسلي للبطاقة'), max_length=40,
                              unique=True)
    issued_at = models.DateField(_('تاريخ الإصدار'), default=date.today)
    expires_at = models.DateField(_('تاريخ الانتهاء'))
    status = models.CharField(_('الحالة'), max_length=20,
                              choices=Status.choices,
                              default=Status.ACTIVE, db_index=True)

    # Generated artifacts
    front_image = models.ImageField(_('وجه البطاقة'), upload_to=card_image_path,
                                    blank=True, null=True)
    back_image = models.ImageField(_('خلف البطاقة'), upload_to=card_image_path,
                                   blank=True, null=True)
    pdf_file = models.FileField(_('ملف PDF'), upload_to=card_image_path,
                                blank=True, null=True)

    qr_data = models.CharField(_('بيانات QR'), max_length=255, blank=True)
    sent_by_email = models.BooleanField(_('أُرسلت بالإيميل'), default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('بطاقة عضوية')
        verbose_name_plural = _('بطاقات العضوية')
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['status', 'expires_at']),
        ]

    def __str__(self):
        return f'{self.serial} — {self.member.full_name_ar}'

    @classmethod
    def make_for_member(cls, member, validity_months=None):
        """Create the next card for a member with a unique serial."""
        validity_months = validity_months or settings.CARD_VALIDITY_MONTHS
        today = date.today()
        expiry = today + relativedelta(months=validity_months)

        # Serial: <membership_number>-<YYYY>
        serial_base = f'{member.membership_number}-{today.year}'
        serial = serial_base
        i = 1
        while cls.objects.filter(serial=serial).exists():
            i += 1
            serial = f'{serial_base}-{i}'

        card = cls.objects.create(
            member=member,
            serial=serial,
            issued_at=today,
            expires_at=expiry,
            status=cls.Status.ACTIVE,
            qr_data=f'{settings.SITE_URL}/cards/verify/{member.membership_number}/',
        )
        # Mark previous active cards as expired
        cls.objects.filter(member=member, status=cls.Status.ACTIVE).exclude(
            pk=card.pk
        ).update(status=cls.Status.EXPIRED)
        return card

    @property
    def is_valid(self):
        return (self.status == self.Status.ACTIVE
                and self.expires_at >= date.today())

    @property
    def days_until_expiry(self):
        return (self.expires_at - date.today()).days
