"""
Payments app models.

- Invoice: monthly invoice for AED 25 (configurable).
- Payment: a payment attempt — either Stripe-confirmed or cash, where
  cash requires approval by the financial officer (`approved_by`).
"""
from decimal import Decimal
from datetime import date

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from members.models import Member

# Re-export subscription models so Django sees them in this app
from .subscription_models import StripeCustomer, Subscription  # noqa: F401


class Invoice(models.Model):
    class Status(models.TextChoices):
        UNPAID = 'unpaid', _('غير مدفوعة')
        PAID = 'paid', _('مدفوعة')
        OVERDUE = 'overdue', _('متأخرة')
        CANCELLED = 'cancelled', _('ملغاة')

    member = models.ForeignKey(
        Member, on_delete=models.CASCADE,
        related_name='invoices', verbose_name=_('العضو'),
    )
    invoice_number = models.CharField(_('رقم الفاتورة'), max_length=30,
                                      unique=True)
    period_year = models.IntegerField(_('السنة'))
    period_month = models.IntegerField(
        _('الشهر'),
        help_text=_('1-12 للفواتير الشهرية، 0 لرسوم الانضمام'),
    )
    amount = models.DecimalField(_('المبلغ'), max_digits=8, decimal_places=2)
    currency = models.CharField(_('العملة'), max_length=3, default='AED')
    status = models.CharField(_('الحالة'), max_length=20,
                              choices=Status.choices,
                              default=Status.UNPAID, db_index=True)
    issued_at = models.DateTimeField(_('تاريخ الإصدار'), default=timezone.now)
    due_date = models.DateField(_('تاريخ الاستحقاق'))
    paid_at = models.DateTimeField(_('تاريخ السداد'), null=True, blank=True)
    description = models.CharField(_('الوصف'), max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('فاتورة')
        verbose_name_plural = _('الفواتير')
        ordering = ['-issued_at']
        unique_together = [('member', 'period_year', 'period_month')]
        indexes = [
            models.Index(fields=['status', 'due_date']),
            models.Index(fields=['member', 'status']),
        ]

    def __str__(self):
        return f'{self.invoice_number} — {self.member.full_name_ar}'

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = self._generate_number()
        super().save(*args, **kwargs)

    def _generate_number(self):
        """INV-{year}{month:02d}-{member_id:06d}-{seq}"""
        prefix = f'INV-{self.period_year}{self.period_month:02d}-{self.member_id:06d}'
        existing = Invoice.objects.filter(
            invoice_number__startswith=prefix
        ).count()
        return f'{prefix}-{existing + 1:02d}'

    @property
    def is_overdue(self):
        return (self.status == self.Status.UNPAID
                and self.due_date < date.today())

    @transaction.atomic
    def mark_paid(self):
        if self.status != self.Status.PAID:
            self.status = self.Status.PAID
            self.paid_at = timezone.now()
            self.save(update_fields=['status', 'paid_at', 'updated_at'])

    @classmethod
    def get_or_create_monthly(cls, member, year, month, amount=None):
        """Idempotent monthly invoice creation."""
        amount = amount or Decimal(str(settings.MONTHLY_FEE_AED))
        # Due date — last day of the month
        from calendar import monthrange
        last_day = monthrange(year, month)[1]
        invoice, created = cls.objects.get_or_create(
            member=member, period_year=year, period_month=month,
            defaults={
                'amount': amount,
                'due_date': date(year, month, last_day),
                'description': f'رسوم العضوية الشهرية - {year}/{month:02d}',
            },
        )
        return invoice, created


class Payment(models.Model):
    class Method(models.TextChoices):
        STRIPE = 'stripe', _('بطاقة (Stripe)')
        CASH = 'cash', _('نقداً')

    class Status(models.TextChoices):
        PENDING = 'pending', _('قيد المعالجة')
        AWAITING_APPROVAL = 'awaiting_approval', _('بانتظار موافقة المسؤول المالي')
        SUCCEEDED = 'succeeded', _('ناجحة')
        FAILED = 'failed', _('فاشلة')
        REFUNDED = 'refunded', _('مستردة')

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT,
                                related_name='payments',
                                verbose_name=_('الفاتورة'))
    member = models.ForeignKey(Member, on_delete=models.PROTECT,
                               related_name='payments',
                               verbose_name=_('العضو'))
    method = models.CharField(_('طريقة الدفع'), max_length=20,
                              choices=Method.choices)
    status = models.CharField(_('الحالة'), max_length=25,
                              choices=Status.choices,
                              default=Status.PENDING, db_index=True)
    amount = models.DecimalField(_('المبلغ'), max_digits=8, decimal_places=2)
    currency = models.CharField(_('العملة'), max_length=3, default='AED')

    # Stripe fields
    stripe_payment_intent = models.CharField(_('Stripe PaymentIntent'),
                                             max_length=120, blank=True,
                                             db_index=True)
    stripe_charge_id = models.CharField(max_length=120, blank=True)

    # Cash fields
    cash_received_by = models.CharField(_('استلمها'), max_length=100, blank=True,
                                        help_text=_('اسم من استلم المبلغ نقداً'))
    cash_reference = models.CharField(_('مرجع الإيصال'), max_length=100,
                                      blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='approved_payments',
        verbose_name=_('وافق عليها المسؤول المالي'),
    )
    approved_at = models.DateTimeField(_('تاريخ الموافقة'), null=True, blank=True)

    notes = models.TextField(_('ملاحظات'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('دفعة')
        verbose_name_plural = _('الدفعات')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.member.full_name_ar} — {self.amount} {self.currency}'

    @transaction.atomic
    def confirm(self, by_user=None):
        """Mark payment as succeeded and the invoice as paid."""
        self.status = self.Status.SUCCEEDED
        if self.method == self.Method.CASH:
            self.approved_by = by_user
            self.approved_at = timezone.now()
        self.save()
        self.invoice.mark_paid()

        # Trigger card issuance if this was the initial fee
        if not self.member.initial_payment_done:
            self.member.initial_payment_done = True
            self.member.save(update_fields=['initial_payment_done'])
            from cards.tasks import issue_membership_card
            issue_membership_card.delay(self.member.id)
