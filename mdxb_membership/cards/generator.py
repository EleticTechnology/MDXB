"""
Membership card image generator.

Designs front + back of the card based on the reference design (red/yellow,
shield logo, photo, member info, validity, QR for verification).

Output: two PNG files saved to MEDIA + a 2-up PDF (front then back).
Designed at 1024x640 (CR-80 5:3 ratio scaled up so it prints well).
"""
import io
import os
from datetime import date

import qrcode
from PIL import Image, ImageDraw, ImageFont
from django.conf import settings
from django.core.files.base import ContentFile

# ---- Colors / sizing ----
CARD_W, CARD_H = 1024, 640
RED_DARK = (138, 13, 24)
RED = (200, 16, 46)
RED_LIGHT = (220, 30, 60)
YELLOW = (255, 209, 0)
WHITE = (255, 255, 255)
DARK = (30, 30, 30)

# Fonts: prefer Amiri (Arabic) and DejaVu (Latin); fall back to default.
def _font(size, bold=False, arabic=False):
    candidates = []
    fonts_dir = os.path.join(settings.BASE_DIR, 'static', 'fonts')
    if arabic:
        candidates += [
            os.path.join(fonts_dir, 'Amiri-Bold.ttf' if bold else 'Amiri-Regular.ttf'),
            '/usr/share/fonts/truetype/kacst/KacstOne.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold
            else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        ]
    else:
        candidates += [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold
            else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_diagonal_lines(draw, color, count=18):
    for i in range(count):
        x = -200 + i * 80
        draw.line([(x, 0), (x + 400, CARD_H)], fill=color, width=2)


def _gradient_bg():
    """Red gradient with a subtle hex pattern."""
    bg = Image.new('RGB', (CARD_W, CARD_H), RED)
    draw = ImageDraw.Draw(bg)
    for y in range(CARD_H):
        ratio = y / CARD_H
        r = int(RED[0] * (1 - ratio * 0.4) + RED_DARK[0] * (ratio * 0.4))
        g = int(RED[1] * (1 - ratio * 0.4) + RED_DARK[1] * (ratio * 0.4))
        b = int(RED[2] * (1 - ratio * 0.4) + RED_DARK[2] * (ratio * 0.4))
        draw.line([(0, y), (CARD_W, y)], fill=(r, g, b))
    _draw_diagonal_lines(draw, (255, 60, 80, 100), count=24)
    # decorative wave
    for i in range(5):
        draw.arc([
            (CARD_W * 0.4, CARD_H * 0.1 + i * 30),
            (CARD_W * 1.4, CARD_H * 0.9 + i * 30),
        ], start=180, end=270, fill=(255, 100, 120), width=3)
    # gold divider
    draw.rectangle([(20, 130), (CARD_W - 20, 134)], fill=YELLOW)
    return bg


def _round_corners(im, radius=40):
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [(0, 0), im.size], radius=radius, fill=255
    )
    out = Image.new('RGBA', im.size)
    out.paste(im, (0, 0), mask)
    return out


def _logo():
    """Load the association logo (place at static/images/logo.png)."""
    path = os.path.join(settings.BASE_DIR, 'static', 'images', 'logo.png')
    if os.path.exists(path):
        return Image.open(path).convert('RGBA')
    # placeholder shield if logo file missing
    img = Image.new('RGBA', (200, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(20, 20), (180, 20), (180, 130), (100, 200), (20, 130)],
              fill=RED, outline=YELLOW)
    return img


def _photo(member):
    """Load uploaded personal photo if available, else placeholder."""
    from members.models import MembershipDocument
    doc = member.documents.filter(
        doc_type=MembershipDocument.DocType.PHOTO
    ).first()
    if doc and doc.file:
        try:
            return Image.open(doc.file.path).convert('RGBA')
        except Exception:
            pass
    img = Image.new('RGBA', (300, 380), (200, 200, 200, 255))
    return img


def render_front(member, card):
    bg = _gradient_bg()
    draw = ImageDraw.Draw(bg)

    # Logo top-left
    logo = _logo().resize((140, 155))
    bg.paste(logo, (40, 25), logo)

    # Photo box (left, below logo) — yellow border
    photo = _photo(member).resize((220, 280))
    photo = _round_corners(photo, radius=15)
    border = Image.new('RGB', (236, 296), YELLOW)
    bg.paste(border, (32, 200))
    bg.paste(photo, (40, 208), photo)

    # Member info (right side)
    f_label_ar = _font(22, arabic=True)
    f_value_ar = _font(28, bold=True, arabic=True)
    f_label = _font(18)
    f_value = _font(22, bold=True)

    x = 320
    y = 200

    # Arabic name
    draw.text((x, y), 'الاسم', font=f_label_ar, fill=YELLOW)
    draw.text((x, y + 26), member.full_name_ar, font=f_value_ar, fill=WHITE)
    y += 80

    # English name
    if member.full_name_en:
        draw.text((x, y), 'Name', font=f_label, fill=YELLOW)
        draw.text((x, y + 22), member.full_name_en, font=f_value, fill=WHITE)
        y += 60

    # Membership number
    draw.text((x, y), 'رقم العضوية / Membership No.', font=f_label, fill=YELLOW)
    draw.text((x, y + 22), member.membership_number or '—',
              font=_font(28, bold=True), fill=WHITE)
    y += 70

    # Validity
    draw.text((x, y), 'الصلاحية / Valid Until', font=f_label, fill=YELLOW)
    draw.text((x, y + 22),
              f'{card.issued_at:%Y-%m-%d}  →  {card.expires_at:%Y-%m-%d}',
              font=f_value, fill=WHITE)

    # Title bottom
    draw.text((40, CARD_H - 50),
              'بطاقة عضوية / Membership Card',
              font=_font(20, arabic=True), fill=YELLOW)

    return _round_corners(bg.convert('RGBA'), radius=40)


def render_back(member, card):
    bg = _gradient_bg()
    draw = ImageDraw.Draw(bg)

    # Logo
    logo = _logo().resize((120, 132))
    bg.paste(logo, (40, 25), logo)

    # Title
    draw.text((180, 50), 'رابطة المريخ بدبي والإمارات الشمالية',
              font=_font(24, bold=True, arabic=True), fill=WHITE)
    draw.text((180, 90), 'Al Merrikh Association — Dubai & Northern Emirates',
              font=_font(14), fill=YELLOW)

    # QR (verification link)
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(card.qr_data or f'{settings.SITE_URL}/cards/verify/{member.membership_number}/')
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color='black', back_color='white').convert('RGB')
    qr_img = qr_img.resize((220, 220))
    bg.paste(qr_img, (CARD_W - 270, 200))

    # Card details (left)
    f_l = _font(18, arabic=True)
    f_v = _font(22, bold=True, arabic=True)
    f_v_en = _font(20, bold=True)
    x = 50
    y = 200
    draw.text((x, y), 'Serial / الرقم التسلسلي:', font=f_l, fill=YELLOW)
    draw.text((x, y + 25), card.serial, font=f_v_en, fill=WHITE)
    y += 70
    draw.text((x, y), 'Issued / تاريخ الإصدار:', font=f_l, fill=YELLOW)
    draw.text((x, y + 25), card.issued_at.strftime('%Y-%m-%d'),
              font=f_v_en, fill=WHITE)
    y += 70
    draw.text((x, y), 'Expires / تاريخ الانتهاء:', font=f_l, fill=YELLOW)
    draw.text((x, y + 25), card.expires_at.strftime('%Y-%m-%d'),
              font=f_v_en, fill=WHITE)

    # Footer note
    draw.text((40, CARD_H - 80),
              'هذه البطاقة ملك للرابطة وصلاحيتها سنة من تاريخ الإصدار.',
              font=_font(14, arabic=True), fill=WHITE)
    draw.text((40, CARD_H - 55),
              'This card remains property of the Association. Valid for 1 year.',
              font=_font(13), fill=YELLOW)
    draw.text((40, CARD_H - 30), settings.SITE_URL,
              font=_font(13), fill=WHITE)

    return _round_corners(bg.convert('RGBA'), radius=40)


def _save_image_to_field(img, field, filename):
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    field.save(filename, ContentFile(buf.getvalue()), save=False)


def generate_card_assets(card):
    """Render front + back PNGs and a combined PDF, attaching to card."""
    member = card.member
    front = render_front(member, card)
    back = render_back(member, card)

    _save_image_to_field(front, card.front_image,
                         f'{card.serial}-front.png')
    _save_image_to_field(back, card.back_image,
                         f'{card.serial}-back.png')

    # Combined PDF (two pages)
    pdf_buf = io.BytesIO()
    front_rgb = Image.new('RGB', front.size, WHITE)
    front_rgb.paste(front, (0, 0), front)
    back_rgb = Image.new('RGB', back.size, WHITE)
    back_rgb.paste(back, (0, 0), back)
    front_rgb.save(pdf_buf, format='PDF', save_all=True,
                   append_images=[back_rgb], resolution=200)
    card.pdf_file.save(f'{card.serial}.pdf',
                       ContentFile(pdf_buf.getvalue()), save=False)

    card.save()
    return card
