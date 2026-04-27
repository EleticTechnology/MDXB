"""Celery tasks: issue card, send by email, renewal reminders."""
import logging
from datetime import date, timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import translation

from members.models import Member
from .models import MembershipCard
from .generator import generate_card_assets

logger = logging.getLogger('mdxb')


@shared_task
def issue_membership_card(member_id):
    """Create card object, render images/PDF, then email it to member."""
    member = Member.objects.get(pk=member_id)
    if not member.membership_number:
        logger.warning('Cannot issue card — member %s has no number', member_id)
        return None

    card = MembershipCard.make_for_member(member)
    generate_card_assets(card)
    send_card_email.delay(card.id)
    return card.id


@shared_task
def send_card_email(card_id):
    card = MembershipCard.objects.select_related('member', 'member__user').get(
        pk=card_id
    )
    member = card.member
    ctx = {
        'member': member,
        'card': card,
        'site_url': settings.SITE_URL,
    }
    with translation.override('ar'):
        text = render_to_string('emails/card_issued.txt', ctx)
        html = render_to_string('emails/card_issued.html', ctx)
    msg = EmailMultiAlternatives(
        subject='بطاقة عضويتك جاهزة - رابطة المريخ',
        body=text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[member.user.email],
    )
    msg.attach_alternative(html, 'text/html')

    if card.pdf_file:
        msg.attach_file(card.pdf_file.path)
    if card.front_image:
        msg.attach_file(card.front_image.path)
    if card.back_image:
        msg.attach_file(card.back_image.path)

    msg.send(fail_silently=False)

    from django.utils import timezone
    card.sent_by_email = True
    card.email_sent_at = timezone.now()
    card.save(update_fields=['sent_by_email', 'email_sent_at'])
    logger.info('Card emailed to %s', member.user.email)


@shared_task
def send_renewal_reminders():
    """
    Send renewal reminders for cards expiring in {30, 14, 7, 1} days.
    Run daily — duplicates avoided by checking days_until_expiry.
    """
    today = date.today()
    targets = [today + timedelta(days=d) for d in (30, 14, 7, 1)]
    qs = MembershipCard.objects.filter(
        status=MembershipCard.Status.ACTIVE,
        expires_at__in=targets,
    ).select_related('member', 'member__user')

    sent = 0
    for card in qs:
        ctx = {
            'card': card,
            'member': card.member,
            'site_url': settings.SITE_URL,
            'days_left': card.days_until_expiry,
        }
        with translation.override('ar'):
            text = render_to_string('emails/renewal_reminder.txt', ctx)
            html = render_to_string('emails/renewal_reminder.html', ctx)
        msg = EmailMultiAlternatives(
            subject=f'تذكير بتجديد بطاقة العضوية ({card.days_until_expiry} يوم)',
            body=text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[card.member.user.email],
        )
        msg.attach_alternative(html, 'text/html')
        try:
            msg.send(fail_silently=False)
            sent += 1
        except Exception:
            logger.exception('Failed to send renewal reminder')

    # Mark expired cards
    expired = MembershipCard.objects.filter(
        status=MembershipCard.Status.ACTIVE, expires_at__lt=today
    ).update(status=MembershipCard.Status.EXPIRED)
    logger.info('Renewal reminders: %d sent, %d marked expired', sent, expired)
    return sent
