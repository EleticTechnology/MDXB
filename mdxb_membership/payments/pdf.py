"""
Render invoice as PDF using ReportLab (Arabic-aware).
"""
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# Try to register an Arabic-capable font (you must place Amiri-Regular.ttf in static/fonts/)
import os
from django.conf import settings

ARABIC_FONT = 'Helvetica'
try:
    font_path = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'Amiri-Regular.ttf')
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont('Amiri', font_path))
        ARABIC_FONT = 'Amiri'
except Exception:
    pass


def render_invoice_pdf(invoice) -> bytes:
    """Generate a one-page bilingual invoice PDF."""
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    # Header
    c.setFillColor(colors.HexColor('#c8102e'))
    c.rect(0, h - 30 * mm, w, 30 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont(ARABIC_FONT, 18)
    c.drawCentredString(w / 2, h - 18 * mm, settings.SITE_NAME_AR)
    c.setFont('Helvetica', 11)
    c.drawCentredString(w / 2, h - 25 * mm, settings.SITE_NAME_EN)

    # Invoice details box
    c.setFillColor(colors.black)
    c.setFont('Helvetica-Bold', 14)
    c.drawString(20 * mm, h - 50 * mm, f'INVOICE / فاتورة')
    c.setFont('Helvetica', 11)
    c.drawString(20 * mm, h - 60 * mm, f'Invoice #: {invoice.invoice_number}')
    c.drawString(20 * mm, h - 67 * mm,
                 f'Date: {invoice.issued_at:%Y-%m-%d}')
    c.drawString(20 * mm, h - 74 * mm,
                 f'Due:  {invoice.due_date:%Y-%m-%d}')

    # Member box (right side)
    c.setFont('Helvetica-Bold', 11)
    c.drawString(120 * mm, h - 60 * mm, 'Member / العضو:')
    c.setFont(ARABIC_FONT, 11)
    c.drawString(120 * mm, h - 67 * mm, invoice.member.full_name_ar)
    c.setFont('Helvetica', 10)
    c.drawString(120 * mm, h - 73 * mm,
                 f'No: {invoice.member.membership_number or "—"}')
    c.drawString(120 * mm, h - 79 * mm,
                 f'Email: {invoice.member.user.email}')

    # Line item table
    y = h - 110 * mm
    c.setFillColor(colors.HexColor('#f0f0f0'))
    c.rect(20 * mm, y, 170 * mm, 10 * mm, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont('Helvetica-Bold', 11)
    c.drawString(25 * mm, y + 3 * mm, 'Description / الوصف')
    c.drawString(150 * mm, y + 3 * mm, 'Amount')
    y -= 10 * mm
    c.setFont('Helvetica', 11)
    c.drawString(25 * mm, y + 3 * mm,
                 invoice.description or 'Membership Fee')
    c.drawString(150 * mm, y + 3 * mm,
                 f'{invoice.amount} {invoice.currency}')

    # Total
    y -= 20 * mm
    c.setFont('Helvetica-Bold', 13)
    c.drawString(120 * mm, y, 'Total:')
    c.drawString(150 * mm, y, f'{invoice.amount} {invoice.currency}')

    # Status
    y -= 20 * mm
    status_color = colors.green if invoice.status == 'paid' else colors.red
    c.setFillColor(status_color)
    c.setFont('Helvetica-Bold', 13)
    c.drawString(20 * mm, y, f'Status: {invoice.get_status_display()}')

    # Footer
    c.setFillColor(colors.grey)
    c.setFont('Helvetica', 9)
    c.drawCentredString(w / 2, 15 * mm, settings.SITE_URL)
    c.drawCentredString(w / 2, 10 * mm,
                        'This invoice is generated automatically — رابطة المريخ')

    c.showPage()
    c.save()
    return buf.getvalue()
