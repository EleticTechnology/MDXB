"""
Stripe Subscription support — recurring monthly billing.

Strategy:
- Each approved member gets exactly one Stripe Customer.
- An active subscription = automatic monthly invoicing on Stripe's side.
- Stripe webhooks (`invoice.payment_succeeded`, `invoice.payment_failed`,
  `customer.subscription.updated`, `customer.subscription.deleted`) keep
  our local Subscription + Invoice + Payment in sync.
- The local monthly-invoice generator (Celery beat) skips members who
  already have an active subscription (Stripe issues invoices itself).
"""
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from members.models import Member


class StripeCustomer(models.Model):
    """1:1 between a Member and a Stripe Customer object."""
    member = models.OneToOneField(
        Member, on_delete=models.CASCADE,
        related_name='stripe_customer',
        verbose_name=_('العضو'),
    )
    stripe_customer_id = models.CharField(_('Stripe Customer ID'),
                                          max_length=120, unique=True)
    default_payment_method = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Stripe Customer')
        verbose_name_plural = _('Stripe Customers')

    def __str__(self):
        return f'{self.member.full_name_ar} — {self.stripe_customer_id}'


class Subscription(models.Model):
    """
    A recurring subscription. We mirror Stripe's status field so
    we can render it on the dashboard without an extra API call.
    """
    class Status(models.TextChoices):
        TRIALING = 'trialing', _('فترة تجريبية')
        ACTIVE = 'active', _('نشط')
        PAST_DUE = 'past_due', _('متأخر')
        UNPAID = 'unpaid', _('غير مدفوع')
        CANCELED = 'canceled', _('ملغي')
        INCOMPLETE = 'incomplete', _('غير مكتمل')
        INCOMPLETE_EXPIRED = 'incomplete_expired', _('منتهي قبل التفعيل')
        PAUSED = 'paused', _('متوقف')

    member = models.ForeignKey(
        Member, on_delete=models.CASCADE,
        related_name='subscriptions', verbose_name=_('العضو'),
    )
    stripe_subscription_id = models.CharField(_('Stripe Subscription ID'),
                                              max_length=120, unique=True)
    stripe_price_id = models.CharField(_('Stripe Price ID'), max_length=120)
    status = models.CharField(_('الحالة'), max_length=25,
                              choices=Status.choices, db_index=True)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)
    canceled_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    amount = models.DecimalField(_('المبلغ الشهري'), max_digits=8,
                                 decimal_places=2,
                                 default=settings.MONTHLY_FEE_AED)
    currency = models.CharField(max_length=3, default='AED')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('اشتراك')
        verbose_name_plural = _('الاشتراكات')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.member.full_name_ar} — {self.get_status_display()}'

    @property
    def is_active(self):
        return self.status in (self.Status.ACTIVE, self.Status.TRIALING)

    @property
    def renews_in_days(self):
        if not self.current_period_end:
            return None
        delta = self.current_period_end - timezone.now()
        return max(0, delta.days)
