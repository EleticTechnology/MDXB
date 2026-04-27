"""
Celery tasks for payments — recurring monthly invoice generation,
overdue marking, and reminder emails.
"""
import logging
from datetime import date

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone, translation

from members.models import Member
from .models import Invoice

logger = logging.getLogger('mdxb')


@shared_task
def generate_monthly_invoices():
    """Create a 25 AED invoice for each active member for the current month."""
    today = date.today()
    qs = Member.objects.filter(
        status=Member.Status.APPROVED,
        initial_payment_done=True,
    )
    created = 0
    for member in qs:
        _, was_created = Invoice.get_or_create_monthly(
            member=member, year=today.year, month=today.month,
        )
        if was_created:
            created += 1
    # Mark previous unpaid invoices as overdue
    Invoice.objects.filter(
        status=Invoice.Status.UNPAID, due_date__lt=today,
    ).update(status=Invoice.Status.OVERDUE)
    logger.info('Monthly invoices: %d created', created)
    return created


@shared_task
def send_monthly_reminders():
    """Email reminders for unpaid invoices (current + overdue)."""
    qs = Invoice.objects.filter(
        status__in=[Invoice.Status.UNPAID, Invoice.Status.OVERDUE]
    ).select_related('member', 'member__user')

    sent = 0
    for invoice in qs:
        ctx = {
            'invoice': invoice,
            'member': invoice.member,
            'site_url': settings.SITE_URL,
        }
        with translation.override('ar'):
            text = render_to_string('emails/payment_reminder.txt', ctx)
            html = render_to_string('emails/payment_reminder.html', ctx)
        msg = EmailMultiAlternatives(
            subject=f'تذكير بسداد رسوم العضوية - {invoice.invoice_number}',
            body=text,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[invoice.member.user.email],
        )
        msg.attach_alternative(html, 'text/html')
        try:
            msg.send(fail_silently=False)
            sent += 1
        except Exception as e:
            logger.exception('Failed to send reminder: %s', e)
    logger.info('Sent %d payment reminders', sent)
    return sent


@shared_task
def send_payment_failed_email(member_id):
    """Stripe subscription payment failed — ask member to update card."""
    from members.models import Member
    member = Member.objects.get(pk=member_id)
    ctx = {
        'member': member,
        'site_url': settings.SITE_URL,
    }
    with translation.override('ar'):
        text = render_to_string('emails/payment_failed.txt', ctx)
        html = render_to_string('emails/payment_failed.html', ctx)
    msg = EmailMultiAlternatives(
        subject='تنبيه: فشل سداد رسوم الاشتراك',
        body=text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[member.user.email],
    )
    msg.attach_alternative(html, 'text/html')
    msg.send(fail_silently=False)
    logger.info('Payment failed email sent to %s', member.user.email)
