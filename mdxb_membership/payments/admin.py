"""Payments admin — financial officer approves cash payments."""
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Invoice, Payment
from .subscription_models import StripeCustomer, Subscription


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'member', 'amount_display',
                    'period_label', 'due_date', 'status_badge', 'issued_at']
    list_filter = ['status', 'period_year']
    search_fields = ['invoice_number', 'member__full_name_ar',
                     'member__membership_number']
    date_hierarchy = 'due_date'
    readonly_fields = ['invoice_number', 'created_at', 'updated_at']

    def amount_display(self, obj):
        return f'{obj.amount} {obj.currency}'
    amount_display.short_description = _('المبلغ')

    def period_label(self, obj):
        if obj.period_month == 0:
            return 'انضمام'
        return f'{obj.period_year}/{obj.period_month:02d}'
    period_label.short_description = _('الفترة')

    def status_badge(self, obj):
        colors = {'unpaid': '#f0ad4e', 'paid': '#5cb85c',
                  'overdue': '#d9534f', 'cancelled': '#999'}
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;'
            'border-radius:3px;font-size:11px">{}</span>',
            colors.get(obj.status, '#999'), obj.get_status_display(),
        )
    status_badge.short_description = _('الحالة')


@admin.action(description=_('الموافقة على الدفعات النقدية المختارة (المسؤول المالي)'))
def approve_cash_payments(modeladmin, request, queryset):
    n = 0
    qs = queryset.filter(method=Payment.Method.CASH,
                         status=Payment.Status.AWAITING_APPROVAL)
    for payment in qs:
        payment.confirm(by_user=request.user)
        n += 1
    messages.success(request, _('تمت الموافقة على %(n)d دفعة') % {'n': n})


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['member', 'invoice_link', 'amount_display',
                    'method', 'status_badge', 'approved_by', 'created_at']
    list_filter = ['status', 'method', 'created_at']
    search_fields = ['member__full_name_ar', 'member__membership_number',
                     'invoice__invoice_number', 'stripe_payment_intent']
    actions = [approve_cash_payments]
    readonly_fields = ['stripe_payment_intent', 'stripe_charge_id',
                       'approved_at', 'created_at', 'updated_at']
    fieldsets = (
        (None, {'fields': ('invoice', 'member', 'method', 'status',
                           'amount', 'currency')}),
        (_('Stripe'), {'fields': ('stripe_payment_intent',
                                  'stripe_charge_id'),
                       'classes': ('collapse',)}),
        (_('نقدي'), {'fields': ('cash_received_by', 'cash_reference',
                                'approved_by', 'approved_at'),
                     'classes': ('collapse',)}),
        (_('ملاحظات'), {'fields': ('notes',)}),
        (_('تواريخ'), {'fields': ('created_at', 'updated_at'),
                       'classes': ('collapse',)}),
    )

    def invoice_link(self, obj):
        return obj.invoice.invoice_number
    invoice_link.short_description = _('الفاتورة')

    def amount_display(self, obj):
        return f'{obj.amount} {obj.currency}'
    amount_display.short_description = _('المبلغ')

    def status_badge(self, obj):
        colors = {
            'pending': '#5bc0de',
            'awaiting_approval': '#f0ad4e',
            'succeeded': '#5cb85c',
            'failed': '#d9534f',
            'refunded': '#777',
        }
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;'
            'border-radius:3px;font-size:11px">{}</span>',
            colors.get(obj.status, '#999'), obj.get_status_display(),
        )
    status_badge.short_description = _('الحالة')

    def save_model(self, request, obj, form, change):
        """If a financial officer toggles a cash payment to succeeded,
        record approval metadata."""
        if (obj.method == Payment.Method.CASH
                and obj.status == Payment.Status.SUCCEEDED
                and not obj.approved_by):
            obj.approved_by = request.user
            obj.approved_at = timezone.now()
        super().save_model(request, obj, form, change)
        # If just marked succeeded, mark invoice paid + trigger card if needed
        if obj.status == Payment.Status.SUCCEEDED:
            obj.invoice.mark_paid()
            if not obj.member.initial_payment_done:
                obj.member.initial_payment_done = True
                obj.member.save(update_fields=['initial_payment_done'])
                from cards.tasks import issue_membership_card
                issue_membership_card.delay(obj.member.id)


@admin.register(StripeCustomer)
class StripeCustomerAdmin(admin.ModelAdmin):
    list_display = ['member', 'stripe_customer_id', 'created_at']
    search_fields = ['stripe_customer_id', 'member__full_name_ar',
                     'member__membership_number']
    readonly_fields = ['stripe_customer_id', 'created_at', 'updated_at']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['member', 'status_badge', 'amount_display',
                    'current_period_end', 'cancel_at_period_end',
                    'created_at']
    list_filter = ['status', 'cancel_at_period_end']
    search_fields = ['stripe_subscription_id', 'member__full_name_ar',
                     'member__membership_number']
    readonly_fields = [f.name for f in Subscription._meta.fields
                       if f.name not in ('member',)]

    def status_badge(self, obj):
        colors = {
            'active': '#5cb85c', 'trialing': '#5bc0de',
            'past_due': '#f0ad4e', 'unpaid': '#d9534f',
            'canceled': '#777', 'incomplete': '#999',
            'incomplete_expired': '#444', 'paused': '#888',
        }
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;'
            'border-radius:3px;font-size:11px">{}</span>',
            colors.get(obj.status, '#999'), obj.get_status_display(),
        )
    status_badge.short_description = _('الحالة')

    def amount_display(self, obj):
        return f'{obj.amount} {obj.currency}/شهر'
    amount_display.short_description = _('المبلغ')
