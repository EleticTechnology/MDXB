"""
Views للوحة الإدارة والتقارير.
كل العروض محمية بـ staff_member_required.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST

from members.models import Member
from payments.models import Invoice, Payment
from . import stats
from .exports import (
    export_members_xlsx,
    export_invoices_xlsx,
    export_payments_xlsx,
    export_overdue_xlsx,
    export_monthly_revenue_xlsx,
    export_accounting_summary_xlsx,
)


# ---------------------------------------------------------------------------
# لوحة المعلومات الرئيسية
# ---------------------------------------------------------------------------
@staff_member_required
def dashboard(request):
    """
    الصفحة الرئيسية للوحة الإدارة - تستبدل صفحة admin/index.
    """
    summary = stats.kpi_summary()
    revenue = stats.monthly_revenue(months=12)
    growth = stats.members_growth(months=12)
    pending = stats.pending_applications()[:8]
    cash_pending = stats.pending_cash_payments()[:8]

    return render(request, 'reports/dashboard.html', {
        'title': 'لوحة الإدارة',
        'summary': summary,
        'revenue_months': revenue,
        'growth_months': growth,
        'pending_applications': pending,
        'pending_cash_payments': cash_pending,
        # JS data
        'revenue_labels': [r['month'] for r in revenue],
        'revenue_values': [float(r['revenue']) for r in revenue],
        'expected_values': [float(r['expected']) for r in revenue],
        'growth_labels': [g['month'] for g in growth],
        'growth_values': [g['n'] for g in growth],
    })


# ---------------------------------------------------------------------------
# تقرير الأعضاء
# ---------------------------------------------------------------------------
@staff_member_required
def members_report(request):
    status_filter = request.GET.get('status', '')

    qs = Member.objects.all().select_related('user').order_by('-submitted_at')
    if status_filter:
        qs = qs.filter(status=status_filter)

    from django.db.models import Count
    by_status_rows = (
        Member.objects.values('status')
        .annotate(n=Count('id'))
        .order_by('-n')
    )
    status_labels_map = dict(Member.Status.choices)
    by_status_pretty = [
        {
            'status': r['status'],
            'label': status_labels_map.get(r['status'], r['status']),
            'n': r['n'],
        }
        for r in by_status_rows
    ]

    return render(request, 'reports/members_report.html', {
        'title': 'تقرير الأعضاء',
        'members': qs[:500],
        'total': qs.count(),
        'by_status': by_status_pretty,
        'status_choices': Member.Status.choices,
        'current_status': status_filter,
    })


# ---------------------------------------------------------------------------
# تقرير الإيرادات الشهرية
# ---------------------------------------------------------------------------
@staff_member_required
def revenue_report(request):
    months = int(request.GET.get('months', 12))
    months = max(1, min(months, 36))

    rows = stats.monthly_revenue(months=months)
    methods = stats.payment_methods_breakdown(months=months)

    total_revenue = sum(r['revenue'] for r in rows)
    total_expected = sum(r['expected'] for r in rows)
    avg_collection = (
        (total_revenue / total_expected * 100).quantize(Decimal('0.01'))
        if total_expected > 0 else Decimal('0')
    )

    return render(request, 'reports/revenue_report.html', {
        'title': 'تقرير الإيرادات',
        'months': months,
        'rows': rows,
        'methods': methods,
        'total_revenue': total_revenue,
        'total_expected': total_expected,
        'avg_collection': avg_collection,
        'chart_labels': [r['month'] for r in rows],
        'chart_revenue': [float(r['revenue']) for r in rows],
        'chart_expected': [float(r['expected']) for r in rows],
        'methods_labels': [m['method_display'] for m in methods],
        'methods_values': [float(m['total']) for m in methods],
    })


# ---------------------------------------------------------------------------
# تقرير المتأخرات + قائمة المتابعة
# ---------------------------------------------------------------------------
@staff_member_required
def overdue_report(request):
    analysis = stats.overdue_analysis()
    members = stats.overdue_members(limit=200)

    return render(request, 'reports/overdue_report.html', {
        'title': 'تقرير المتأخرات',
        'analysis': analysis,
        'members': members,
        'aging_labels': [r['label'] for r in analysis['rows']],
        'aging_values': [float(r['amount']) for r in analysis['rows']],
    })


# ---------------------------------------------------------------------------
# الحسابات المالية (سنوية)
# ---------------------------------------------------------------------------
@staff_member_required
def accounting_report(request):
    today = timezone.localdate()
    year = int(request.GET.get('year', today.year))

    summary = stats.accounting_summary(year=year)
    available_years = list(
        Invoice.objects.values_list('period_year', flat=True)
        .distinct()
        .order_by('-period_year')
    )
    if today.year not in available_years:
        available_years = [today.year] + available_years

    return render(request, 'reports/accounting_report.html', {
        'title': f'الميزان المالي - {year}',
        'summary': summary,
        'available_years': available_years,
        'current_year': year,
    })


# ---------------------------------------------------------------------------
# طابور المسؤول المالي - الموافقة على الدفعات النقدية
# ---------------------------------------------------------------------------
@staff_member_required
def cash_queue(request):
    cash = stats.pending_cash_payments()
    return render(request, 'reports/cash_queue.html', {
        'title': 'الموافقات النقدية المعلّقة',
        'rows': cash,
        'count': len(cash),
    })


@staff_member_required
@require_POST
def approve_cash_payment(request, payment_id):
    payment = get_object_or_404(Payment, pk=payment_id)
    if (payment.method != Payment.Method.CASH
            or payment.status != Payment.Status.AWAITING_APPROVAL):
        messages.error(request, 'هذه الدفعة لا تحتاج موافقة.')
    else:
        payment.confirm(by_user=request.user)
        messages.success(
            request,
            f'تمت الموافقة على دفعة #{payment.id} بمبلغ {payment.amount} '
            f'{payment.currency} للعضو {payment.member.full_name_ar}.'
        )
    return redirect('reports:cash_queue')


@staff_member_required
@require_POST
def reject_cash_payment(request, payment_id):
    payment = get_object_or_404(Payment, pk=payment_id)
    if (payment.method != Payment.Method.CASH
            or payment.status != Payment.Status.AWAITING_APPROVAL):
        messages.error(request, 'هذه الدفعة لا تحتاج رفض.')
    else:
        payment.status = Payment.Status.FAILED
        payment.notes = (payment.notes or '') + (
            f'\n[REJECTED by {request.user} on '
            f'{timezone.now().isoformat()}]'
        )
        payment.save(update_fields=['status', 'notes', 'updated_at'])
        messages.warning(request, f'تم رفض دفعة #{payment.id}.')
    return redirect('reports:cash_queue')


# ---------------------------------------------------------------------------
# تصدير Excel
# ---------------------------------------------------------------------------
@staff_member_required
def export_members(request):
    return export_members_xlsx()


@staff_member_required
def export_invoices(request):
    year = request.GET.get('year')
    return export_invoices_xlsx(year=int(year) if year else None)


@staff_member_required
def export_payments(request):
    year = request.GET.get('year')
    return export_payments_xlsx(year=int(year) if year else None)


@staff_member_required
def export_overdue(request):
    return export_overdue_xlsx()


@staff_member_required
def export_revenue(request):
    months = int(request.GET.get('months', 12))
    return export_monthly_revenue_xlsx(months=months)


@staff_member_required
def export_accounting(request):
    today = timezone.localdate()
    year = int(request.GET.get('year', today.year))
    return export_accounting_summary_xlsx(year=year)
