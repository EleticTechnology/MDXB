"""
تصدير التقارير إلى Excel باستخدام openpyxl.
كل دالة تُرجِع HttpResponse مع ملف .xlsx جاهز للتنزيل.
"""
from datetime import datetime
from decimal import Decimal
from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from members.models import Member
from payments.models import Invoice, Payment
from . import stats


# ---------------------------------------------------------------------------
# تنسيقات مشتركة
# ---------------------------------------------------------------------------
HEADER_FILL = PatternFill('solid', fgColor='C8102E')
HEADER_FONT = Font(name='Arial', bold=True, color='FFFFFF', size=11)
TITLE_FONT = Font(name='Arial', bold=True, size=14, color='C8102E')
THIN = Side(border_style='thin', color='E5E7EB')
BORDER = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
CENTER = Alignment(horizontal='center', vertical='center')
RIGHT = Alignment(horizontal='right', vertical='center')


def _new_workbook(sheet_title: str, page_title: str | None = None):
    """إنشاء workbook فارغ مع صف عنوان أنيق."""
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]  # حد Excel
    ws.sheet_view.rightToLeft = True
    if page_title:
        ws['A1'] = page_title
        ws['A1'].font = TITLE_FONT
        ws['A2'] = (
            f'تاريخ التصدير: '
            f'{timezone.now().strftime("%Y-%m-%d %H:%M")}'
        )
        ws['A2'].font = Font(italic=True, color='6B7280', size=9)
    return wb, ws


def _write_headers(ws, headers, start_row=4):
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=col_idx, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = BORDER


def _autosize(ws, max_width=40):
    for col_cells in ws.columns:
        col_letter = get_column_letter(col_cells[0].column)
        max_len = 10
        for cell in col_cells:
            if cell.value is not None:
                max_len = max(max_len, min(len(str(cell.value)) + 2, max_width))
        ws.column_dimensions[col_letter].width = max_len


def _xlsx_response(wb, filename: str) -> HttpResponse:
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    response = HttpResponse(
        buf.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        ),
    )
    safe_name = filename.replace(' ', '_')
    response['Content-Disposition'] = (
        f'attachment; filename="{safe_name}_'
        f'{timezone.now().strftime("%Y%m%d_%H%M")}.xlsx"'
    )
    return response


# ---------------------------------------------------------------------------
# تصدير الأعضاء
# ---------------------------------------------------------------------------
def export_members_xlsx(status: str | None = None) -> HttpResponse:
    qs = Member.objects.all().select_related('user').order_by('-submitted_at')
    if status:
        qs = qs.filter(status=status)

    wb, ws = _new_workbook('الأعضاء', 'تقرير الأعضاء')
    headers = [
        'رقم العضوية', 'الاسم بالعربية', 'الاسم بالإنجليزية',
        'البريد الإلكتروني', 'الهاتف', 'تاريخ الميلاد',
        'الجواز', 'الهوية الإماراتية', 'العنوان', 'المهنة',
        'الحالة', 'تاريخ الإرسال', 'تاريخ المراجعة', 'سبب الرفض',
    ]
    _write_headers(ws, headers, start_row=4)

    for row_idx, m in enumerate(qs, start=5):
        cells = [
            m.membership_number or '',
            m.full_name_ar,
            m.full_name_en or '',
            m.user.email if m.user else '',
            str(m.phone) if m.phone else '',
            m.date_of_birth.strftime('%Y-%m-%d') if m.date_of_birth else '',
            m.passport_number,
            m.emirates_id,
            m.address,
            m.occupation,
            m.get_status_display(),
            m.submitted_at.strftime('%Y-%m-%d') if m.submitted_at else '',
            m.reviewed_at.strftime('%Y-%m-%d') if m.reviewed_at else '',
            m.rejection_reason or '',
        ]
        for col_idx, val in enumerate(cells, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = RIGHT
            cell.border = BORDER

    _autosize(ws)
    return _xlsx_response(wb, 'members_report')


# ---------------------------------------------------------------------------
# تصدير الفواتير
# ---------------------------------------------------------------------------
def export_invoices_xlsx(year: int | None = None) -> HttpResponse:
    qs = Invoice.objects.select_related('member').order_by('-issued_at')
    if year:
        qs = qs.filter(period_year=year)

    title = (
        f'تقرير الفواتير - {year}' if year else 'تقرير الفواتير - كل السنوات'
    )
    wb, ws = _new_workbook('الفواتير', title)
    headers = [
        'رقم الفاتورة', 'العضو', 'رقم العضوية', 'الفترة',
        'المبلغ', 'العملة', 'الحالة',
        'تاريخ الإصدار', 'تاريخ الاستحقاق', 'تاريخ السداد', 'الوصف',
    ]
    _write_headers(ws, headers)

    total_paid = Decimal('0')
    total_unpaid = Decimal('0')

    for row_idx, inv in enumerate(qs, start=5):
        period = (
            'انضمام' if inv.period_month == 0
            else f'{inv.period_year}/{inv.period_month:02d}'
        )
        cells = [
            inv.invoice_number,
            inv.member.full_name_ar if inv.member else '',
            (inv.member.membership_number or '')
            if inv.member else '',
            period,
            float(inv.amount),
            inv.currency,
            inv.get_status_display(),
            inv.issued_at.strftime('%Y-%m-%d') if inv.issued_at else '',
            inv.due_date.strftime('%Y-%m-%d') if inv.due_date else '',
            inv.paid_at.strftime('%Y-%m-%d') if inv.paid_at else '',
            inv.description or '',
        ]
        for col_idx, val in enumerate(cells, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = RIGHT
            cell.border = BORDER
            if col_idx == 5:
                cell.number_format = '#,##0.00'

        if inv.status == Invoice.Status.PAID:
            total_paid += inv.amount
        elif inv.status in (Invoice.Status.UNPAID, Invoice.Status.OVERDUE):
            total_unpaid += inv.amount

    # صف الإجماليات
    summary_row = qs.count() + 5 + 1
    ws.cell(row=summary_row, column=4, value='إجمالي مُحصَّل:').font = Font(bold=True)
    ws.cell(row=summary_row, column=5, value=float(total_paid)).font = Font(bold=True, color='16A34A')
    ws.cell(row=summary_row + 1, column=4, value='إجمالي غير مدفوع:').font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=5, value=float(total_unpaid)).font = Font(bold=True, color='DC2626')

    _autosize(ws)
    return _xlsx_response(wb, 'invoices_report')


# ---------------------------------------------------------------------------
# تصدير المدفوعات
# ---------------------------------------------------------------------------
def export_payments_xlsx(year: int | None = None) -> HttpResponse:
    qs = Payment.objects.select_related('member', 'invoice', 'approved_by').order_by('-created_at')
    if year:
        qs = qs.filter(created_at__year=year)

    title = f'تقرير المدفوعات - {year}' if year else 'تقرير المدفوعات'
    wb, ws = _new_workbook('المدفوعات', title)
    headers = [
        'العضو', 'رقم العضوية', 'الفاتورة', 'المبلغ', 'العملة',
        'الطريقة', 'الحالة', 'مرجع نقدي', 'وافق عليها',
        'تاريخ الإنشاء', 'تاريخ الموافقة',
    ]
    _write_headers(ws, headers)

    for row_idx, p in enumerate(qs, start=5):
        cells = [
            p.member.full_name_ar if p.member else '',
            (p.member.membership_number or '') if p.member else '',
            p.invoice.invoice_number if p.invoice else '',
            float(p.amount),
            p.currency,
            p.get_method_display(),
            p.get_status_display(),
            p.cash_reference or '',
            p.approved_by.email if p.approved_by else '',
            p.created_at.strftime('%Y-%m-%d %H:%M') if p.created_at else '',
            p.approved_at.strftime('%Y-%m-%d %H:%M') if p.approved_at else '',
        ]
        for col_idx, val in enumerate(cells, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = RIGHT
            cell.border = BORDER
            if col_idx == 4:
                cell.number_format = '#,##0.00'

    _autosize(ws)
    return _xlsx_response(wb, 'payments_report')


# ---------------------------------------------------------------------------
# تصدير المتأخرات
# ---------------------------------------------------------------------------
def export_overdue_xlsx() -> HttpResponse:
    members = stats.overdue_members(limit=10000)
    analysis = stats.overdue_analysis()

    wb, ws = _new_workbook('المتأخرات', 'تقرير المتأخرات')

    # ملخص بالأعلى
    ws['A4'] = 'ملخص حسب فترة التأخير'
    ws['A4'].font = Font(bold=True, size=12)
    summary_headers = ['الفترة', 'عدد الفواتير', 'الإجمالي AED']
    _write_headers(ws, summary_headers, start_row=5)
    for row_idx, r in enumerate(analysis['rows'], start=6):
        ws.cell(row=row_idx, column=1, value=r['label']).border = BORDER
        ws.cell(row=row_idx, column=2, value=r['count']).border = BORDER
        c = ws.cell(row=row_idx, column=3, value=float(r['amount']))
        c.border = BORDER
        c.number_format = '#,##0.00'

    # إجمالي
    total_row = 6 + len(analysis['rows'])
    ws.cell(row=total_row, column=1, value='الإجمالي').font = Font(bold=True)
    ws.cell(row=total_row, column=2, value=analysis['total_count']).font = Font(bold=True)
    cell = ws.cell(row=total_row, column=3, value=float(analysis['total_amount']))
    cell.font = Font(bold=True, color='DC2626')
    cell.number_format = '#,##0.00'

    # قائمة الأعضاء
    list_start = total_row + 3
    ws.cell(row=list_start, column=1, value='الأعضاء المتأخرون').font = Font(bold=True, size=12)

    list_headers = ['رقم العضوية', 'الاسم', 'الهاتف', 'عدد الفواتير', 'الإجمالي']
    _write_headers(ws, list_headers, start_row=list_start + 1)

    for row_idx, m in enumerate(members, start=list_start + 2):
        ws.cell(row=row_idx, column=1, value=m.get('membership_number') or '').border = BORDER
        ws.cell(row=row_idx, column=2, value=m['full_name_ar']).border = BORDER
        ws.cell(row=row_idx, column=3, value=str(m.get('phone') or '')).border = BORDER
        ws.cell(row=row_idx, column=4, value=m['overdue_count']).border = BORDER
        c = ws.cell(row=row_idx, column=5, value=float(m['overdue_amount']))
        c.border = BORDER
        c.number_format = '#,##0.00'

    _autosize(ws)
    return _xlsx_response(wb, 'overdue_report')


# ---------------------------------------------------------------------------
# تصدير الإيرادات الشهرية
# ---------------------------------------------------------------------------
def export_monthly_revenue_xlsx(months: int = 12) -> HttpResponse:
    rows = stats.monthly_revenue(months=months)
    methods = stats.payment_methods_breakdown(months=months)

    wb, ws = _new_workbook(
        'الإيرادات', f'تقرير الإيرادات - آخر {months} شهراً'
    )
    headers = ['الشهر', 'عدد الفواتير المدفوعة',
               'المُحصَّل', 'المُصدَر', 'نسبة التحصيل %']
    _write_headers(ws, headers)

    total_revenue = Decimal('0')
    total_expected = Decimal('0')
    for row_idx, r in enumerate(rows, start=5):
        ws.cell(row=row_idx, column=1, value=r['month']).border = BORDER
        ws.cell(row=row_idx, column=2, value=r['count']).border = BORDER
        c = ws.cell(row=row_idx, column=3, value=float(r['revenue']))
        c.border = BORDER; c.number_format = '#,##0.00'
        c = ws.cell(row=row_idx, column=4, value=float(r['expected']))
        c.border = BORDER; c.number_format = '#,##0.00'
        ws.cell(row=row_idx, column=5, value=float(r['collection_rate'])).border = BORDER
        total_revenue += r['revenue']
        total_expected += r['expected']

    end_row = len(rows) + 5
    ws.cell(row=end_row, column=1, value='الإجمالي').font = Font(bold=True)
    ws.cell(row=end_row, column=3, value=float(total_revenue)).font = Font(bold=True, color='16A34A')
    ws.cell(row=end_row, column=3).number_format = '#,##0.00'
    ws.cell(row=end_row, column=4, value=float(total_expected)).font = Font(bold=True)
    ws.cell(row=end_row, column=4).number_format = '#,##0.00'

    # ورقة طرق الدفع
    ws2 = wb.create_sheet('طرق الدفع')
    ws2.sheet_view.rightToLeft = True
    method_headers = ['الطريقة', 'عدد المعاملات', 'الإجمالي', 'النسبة %']
    _write_headers(ws2, method_headers, start_row=2)
    for row_idx, m in enumerate(methods, start=3):
        ws2.cell(row=row_idx, column=1, value=m['method_display']).border = BORDER
        ws2.cell(row=row_idx, column=2, value=m['count']).border = BORDER
        c = ws2.cell(row=row_idx, column=3, value=float(m['total']))
        c.border = BORDER; c.number_format = '#,##0.00'
        ws2.cell(row=row_idx, column=4, value=float(m['percent'])).border = BORDER

    _autosize(ws)
    _autosize(ws2)
    return _xlsx_response(wb, 'monthly_revenue')


# ---------------------------------------------------------------------------
# تصدير الميزان السنوي
# ---------------------------------------------------------------------------
def export_accounting_summary_xlsx(year: int) -> HttpResponse:
    summary = stats.accounting_summary(year=year)

    wb, ws = _new_workbook('الميزان', f'الميزان المالي - {year}')

    # كشف الحساب
    ws['A4'] = 'كشف الحساب'
    ws['A4'].font = Font(bold=True, size=12)

    rows_data = [
        ('عدد الفواتير المُصدَرة', summary['invoices_count']),
        ('إجمالي المُصدَر (AED)', float(summary['issued_total'])),
        ('— المُحصَّل', float(summary['paid_total'])),
        ('— غير المدفوع / المتأخر', float(summary['unpaid_total'])),
        ('— الملغي', float(summary['cancelled_total'])),
        ('نسبة التحصيل %', float(summary['collection_rate'])),
    ]
    for row_idx, (label, val) in enumerate(rows_data, start=6):
        ws.cell(row=row_idx, column=1, value=label).font = Font(bold=True)
        c = ws.cell(row=row_idx, column=2, value=val)
        c.alignment = RIGHT
        if isinstance(val, float):
            c.number_format = '#,##0.00'

    # توزيع المدفوعات حسب الطريقة
    methods_start = 6 + len(rows_data) + 2
    ws.cell(row=methods_start, column=1,
            value='المُحصَّلات حسب الطريقة').font = Font(bold=True, size=12)
    _write_headers(
        ws, ['الطريقة', 'العدد', 'الإجمالي AED'],
        start_row=methods_start + 1,
    )
    for row_idx, m in enumerate(
        summary['by_method'], start=methods_start + 2
    ):
        ws.cell(row=row_idx, column=1, value=m['method']).border = BORDER
        ws.cell(row=row_idx, column=2, value=m['count']).border = BORDER
        c = ws.cell(row=row_idx, column=3, value=float(m['total']))
        c.border = BORDER; c.number_format = '#,##0.00'

    _autosize(ws)
    return _xlsx_response(wb, f'accounting_{year}')
