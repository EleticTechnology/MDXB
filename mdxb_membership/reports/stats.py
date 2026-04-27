"""
طبقة الإحصائيات (Aggregations) — تُستخدم في:
  - لوحة الإدارة الرئيسية (KPIs)
  - صفحات التقارير
  - تصدير Excel

كل دالة تُرجِع dict أو list من dicts جاهز للعرض في القوالب أو التصدير.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import (
    Count, Sum, Q, F, DecimalField, IntegerField, Value, Case, When,
)
from django.db.models.functions import (
    TruncMonth, TruncDate, Coalesce,
)
from django.utils import timezone

from members.models import Member, MembershipDocument
from payments.models import Invoice, Payment
from payments.subscription_models import Subscription
from cards.models import MembershipCard


# ---------------------------------------------------------------------------
# مؤشرات الأداء الرئيسية (KPIs)
# ---------------------------------------------------------------------------
def kpi_summary() -> dict:
    """
    أهم الأرقام للوحة المعلومات في صفحة واحدة.
    """
    today = timezone.localdate()
    month_start = today.replace(day=1)

    members_qs = Member.objects.all()
    invoices_qs = Invoice.objects.all()

    # الأعضاء حسب الحالة
    by_status = dict(
        members_qs.values_list('status').annotate(n=Count('id'))
    )

    # الإيرادات الفعلية = مجموع الفواتير المدفوعة
    revenue_total = invoices_qs.filter(status=Invoice.Status.PAID).aggregate(
        total=Coalesce(Sum('amount'), Value(Decimal('0')),
                       output_field=DecimalField()),
    )['total']

    # إيرادات الشهر الحالي
    revenue_this_month = invoices_qs.filter(
        status=Invoice.Status.PAID, paid_at__date__gte=month_start
    ).aggregate(
        total=Coalesce(Sum('amount'), Value(Decimal('0')),
                       output_field=DecimalField()),
    )['total']

    # المتأخّرات
    overdue = invoices_qs.filter(
        status__in=[Invoice.Status.UNPAID, Invoice.Status.OVERDUE],
        due_date__lt=today,
    )
    overdue_total = overdue.aggregate(
        total=Coalesce(Sum('amount'), Value(Decimal('0')),
                       output_field=DecimalField()),
    )['total']

    # طلبات قيد المراجعة
    pending_apps = members_qs.filter(status=Member.Status.PENDING).count()

    # دفعات نقدية بانتظار موافقة المسؤول المالي
    pending_cash = Payment.objects.filter(
        method=Payment.Method.CASH,
        status=Payment.Status.AWAITING_APPROVAL,
    ).count()

    # الاشتراكات التلقائية الفعّالة
    active_subs = Subscription.objects.filter(
        status__in=['active', 'trialing']
    ).count()

    # البطاقات الفعّالة
    active_cards = MembershipCard.objects.filter(
        status=MembershipCard.Status.ACTIVE,
        expires_at__gte=today,
    ).count()

    return {
        'total_members': members_qs.count(),
        'approved_members': by_status.get('approved', 0),
        'pending_members': by_status.get('pending', 0),
        'rejected_members': by_status.get('rejected', 0),
        'suspended_members': by_status.get('suspended', 0),
        'revenue_total': revenue_total,
        'revenue_this_month': revenue_this_month,
        'overdue_total': overdue_total,
        'overdue_count': overdue.count(),
        'pending_applications': pending_apps,
        'pending_cash_payments': pending_cash,
        'active_subscriptions': active_subs,
        'active_cards': active_cards,
        'today': today,
    }


# ---------------------------------------------------------------------------
# نمو الأعضاء
# ---------------------------------------------------------------------------
def members_growth(months: int = 12) -> list:
    """
    قائمة آخر N شهراً مع عدد الأعضاء المُعتمدين خلال كل شهر.
    """
    today = timezone.localdate()
    start = (today.replace(day=1)
             - timedelta(days=32 * (months - 1))).replace(day=1)

    rows = (
        Member.objects.filter(
            reviewed_at__date__gte=start,
            status=Member.Status.APPROVED,
        )
        .annotate(month=TruncMonth('reviewed_at'))
        .values('month')
        .annotate(n=Count('id'))
        .order_by('month')
    )
    by_month = {r['month'].date().replace(day=1): r['n'] for r in rows}

    out = []
    cur = start
    while cur <= today:
        label = cur.strftime('%Y-%m')
        out.append({'month': label, 'n': by_month.get(cur, 0)})
        # next month
        if cur.month == 12:
            cur = cur.replace(year=cur.year + 1, month=1)
        else:
            cur = cur.replace(month=cur.month + 1)
    return out


# ---------------------------------------------------------------------------
# الإيرادات الشهرية (آخر N شهراً)
# ---------------------------------------------------------------------------
def monthly_revenue(months: int = 12) -> list:
    """
    قائمة dict: {month, revenue, count, expected, collection_rate}.
    """
    today = timezone.localdate()
    start = (today.replace(day=1)
             - timedelta(days=32 * (months - 1))).replace(day=1)

    paid = (
        Invoice.objects.filter(
            status=Invoice.Status.PAID,
            paid_at__date__gte=start,
        )
        .annotate(m=TruncMonth('paid_at'))
        .values('m')
        .annotate(
            revenue=Sum('amount'),
            count=Count('id'),
        )
        .order_by('m')
    )
    paid_by_month = {
        r['m'].date().replace(day=1): {
            'revenue': r['revenue'] or Decimal('0'),
            'count': r['count'],
        }
        for r in paid
    }

    issued = (
        Invoice.objects.filter(issued_at__date__gte=start)
        .annotate(m=TruncMonth('issued_at'))
        .values('m')
        .annotate(expected=Sum('amount'))
        .order_by('m')
    )
    issued_by_month = {
        r['m'].date().replace(day=1): r['expected'] or Decimal('0')
        for r in issued
    }

    out = []
    cur = start
    while cur <= today:
        revenue = paid_by_month.get(cur, {}).get('revenue', Decimal('0'))
        count = paid_by_month.get(cur, {}).get('count', 0)
        expected = issued_by_month.get(cur, Decimal('0'))
        rate = (
            (revenue / expected * 100).quantize(Decimal('0.01'))
            if expected > 0 else Decimal('0')
        )
        out.append({
            'month': cur.strftime('%Y-%m'),
            'revenue': revenue,
            'count': count,
            'expected': expected,
            'collection_rate': rate,
        })
        if cur.month == 12:
            cur = cur.replace(year=cur.year + 1, month=1)
        else:
            cur = cur.replace(month=cur.month + 1)
    return out


# ---------------------------------------------------------------------------
# تحليل المتأخرات
# ---------------------------------------------------------------------------
def overdue_analysis() -> dict:
    """
    تجميع المتأخرات حسب فترة التأخير: 1-30، 31-60، 61-90، 90+ يوم.
    """
    today = timezone.localdate()
    overdue = Invoice.objects.filter(
        status__in=[Invoice.Status.UNPAID, Invoice.Status.OVERDUE],
        due_date__lt=today,
    )

    buckets = [
        ('1-30', 1, 30),
        ('31-60', 31, 60),
        ('61-90', 61, 90),
        ('90+', 91, 99999),
    ]

    rows = []
    grand = Decimal('0')
    grand_count = 0
    for label, lo, hi in buckets:
        hi_date = today - timedelta(days=lo)   # أقدم تاريخ في النطاق
        lo_date = today - timedelta(days=hi)   # أحدث تاريخ في النطاق
        bucket_qs = overdue.filter(due_date__gte=lo_date, due_date__lte=hi_date)
        amount = bucket_qs.aggregate(
            t=Coalesce(Sum('amount'), Value(Decimal('0')),
                       output_field=DecimalField()),
        )['t']
        count = bucket_qs.count()
        rows.append({
            'label': f'{label} يوم',
            'amount': amount,
            'count': count,
        })
        grand += amount
        grand_count += count

    return {
        'rows': rows,
        'total_amount': grand,
        'total_count': grand_count,
    }


# ---------------------------------------------------------------------------
# قائمة الأعضاء المتأخرين (للمتابعة)
# ---------------------------------------------------------------------------
def overdue_members(limit: int = 50) -> list:
    """
    أعلى N عضو لديهم فواتير متأخرة، مع المبلغ الإجمالي وأقدم تاريخ استحقاق.
    """
    today = timezone.localdate()
    return list(
        Member.objects.filter(
            invoices__status__in=[Invoice.Status.UNPAID,
                                  Invoice.Status.OVERDUE],
            invoices__due_date__lt=today,
        )
        .annotate(
            overdue_amount=Sum(
                'invoices__amount',
                filter=Q(invoices__status__in=[
                    Invoice.Status.UNPAID, Invoice.Status.OVERDUE,
                ]) & Q(invoices__due_date__lt=today),
            ),
            overdue_count=Count(
                'invoices',
                filter=Q(invoices__status__in=[
                    Invoice.Status.UNPAID, Invoice.Status.OVERDUE,
                ]) & Q(invoices__due_date__lt=today),
            ),
        )
        .order_by('-overdue_amount')
        .values(
            'id', 'membership_number', 'full_name_ar', 'phone',
            'overdue_amount', 'overdue_count',
        )[:limit]
    )


# ---------------------------------------------------------------------------
# تحليل طرق الدفع
# ---------------------------------------------------------------------------
def payment_methods_breakdown(months: int = 12) -> list:
    """
    توزيع المدفوعات الناجحة حسب الطريقة (Stripe / Cash) خلال آخر N شهراً.
    """
    today = timezone.localdate()
    start = today - timedelta(days=30 * months)

    rows = (
        Payment.objects.filter(
            status=Payment.Status.SUCCEEDED,
            created_at__date__gte=start,
        )
        .values('method')
        .annotate(
            count=Count('id'),
            total=Coalesce(Sum('amount'), Value(Decimal('0')),
                           output_field=DecimalField()),
        )
        .order_by('-total')
    )
    out = []
    grand = sum((r['total'] or Decimal('0')) for r in rows) or Decimal('1')
    for r in rows:
        amt = r['total'] or Decimal('0')
        out.append({
            'method': r['method'],
            'method_display': dict(Payment.Method.choices).get(
                r['method'], r['method']),
            'count': r['count'],
            'total': amt,
            'percent': (amt / grand * 100).quantize(Decimal('0.01')),
        })
    return out


# ---------------------------------------------------------------------------
# الدفعات النقدية بانتظار الموافقة (للمسؤول المالي)
# ---------------------------------------------------------------------------
def pending_cash_payments() -> list:
    return list(
        Payment.objects.filter(
            method=Payment.Method.CASH,
            status=Payment.Status.AWAITING_APPROVAL,
        )
        .select_related('member', 'invoice')
        .order_by('created_at')
        .values(
            'id', 'amount', 'currency', 'created_at', 'cash_reference',
            'cash_received_by', 'notes',
            'member__id', 'member__full_name_ar', 'member__membership_number',
            'invoice__id', 'invoice__invoice_number',
        )
    )


# ---------------------------------------------------------------------------
# طلبات الانضمام بانتظار المراجعة
# ---------------------------------------------------------------------------
def pending_applications() -> list:
    return list(
        Member.objects.filter(status=Member.Status.PENDING)
        .annotate(docs=Count('documents'))
        .order_by('submitted_at')
        .values(
            'id', 'full_name_ar', 'full_name_en', 'phone',
            'emirates_id', 'submitted_at', 'docs',
        )
    )


# ---------------------------------------------------------------------------
# ملخص مالي (للحسابات)
# ---------------------------------------------------------------------------
def accounting_summary(year: int | None = None) -> dict:
    """
    ميزان مبسّط للسنة: المُحصَّل، المُصدَر، المتأخر، نسبة التحصيل.
    """
    if year is None:
        year = timezone.localdate().year

    qs = Invoice.objects.filter(period_year=year)

    issued_total = qs.aggregate(
        t=Coalesce(Sum('amount'), Value(Decimal('0')),
                   output_field=DecimalField()),
    )['t']
    paid_total = qs.filter(status=Invoice.Status.PAID).aggregate(
        t=Coalesce(Sum('amount'), Value(Decimal('0')),
                   output_field=DecimalField()),
    )['t']
    unpaid_total = qs.filter(
        status__in=[Invoice.Status.UNPAID, Invoice.Status.OVERDUE]
    ).aggregate(
        t=Coalesce(Sum('amount'), Value(Decimal('0')),
                   output_field=DecimalField()),
    )['t']
    cancelled_total = qs.filter(status=Invoice.Status.CANCELLED).aggregate(
        t=Coalesce(Sum('amount'), Value(Decimal('0')),
                   output_field=DecimalField()),
    )['t']

    rate = (
        (paid_total / issued_total * 100).quantize(Decimal('0.01'))
        if issued_total > 0 else Decimal('0')
    )

    # دفعات هذه السنة حسب الطريقة
    by_method = (
        Payment.objects.filter(
            status=Payment.Status.SUCCEEDED,
            created_at__year=year,
        )
        .values('method')
        .annotate(
            count=Count('id'),
            total=Coalesce(Sum('amount'), Value(Decimal('0')),
                           output_field=DecimalField()),
        )
    )

    return {
        'year': year,
        'invoices_count': qs.count(),
        'issued_total': issued_total,
        'paid_total': paid_total,
        'unpaid_total': unpaid_total,
        'cancelled_total': cancelled_total,
        'collection_rate': rate,
        'by_method': list(by_method),
    }
