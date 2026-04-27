"""
Celery tasks for the members app.

These send email notifications asynchronously so the request-response
cycle stays fast. They run on the same Debian server via a `celery worker`
systemd unit (see deployment/).
"""
import logging
from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import translation

from .models import Member

logger = logging.getLogger('mdxb')


def _send_html_email(subject, to_email, template_base, context, lang='ar'):
    """Render bilingual templates and send."""
    with translation.override(lang):
        text_body = render_to_string(f'emails/{template_base}.txt', context)
        html_body = render_to_string(f'emails/{template_base}.html', context)
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
        )
        msg.attach_alternative(html_body, 'text/html')
        msg.send(fail_silently=False)


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_submission_received_email(member_id):
    member = Member.objects.get(pk=member_id)
    ctx = {
        'member': member,
        'site_name': settings.SITE_NAME_AR,
        'site_url': settings.SITE_URL,
    }
    _send_html_email(
        subject='تم استلام طلب العضوية - رابطة المريخ',
        to_email=member.user.email,
        template_base='submission_received',
        context=ctx,
    )
    logger.info('Submission email sent to %s', member.user.email)


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_approval_email(member_id):
    member = Member.objects.get(pk=member_id)
    ctx = {
        'member': member,
        'site_name': settings.SITE_NAME_AR,
        'site_url': settings.SITE_URL,
        'login_url': f'{settings.SITE_URL}/login/',
        'monthly_fee': settings.MONTHLY_FEE_AED,
    }
    _send_html_email(
        subject=f'تمت الموافقة على عضويتك — رقم العضوية {member.membership_number}',
        to_email=member.user.email,
        template_base='approval',
        context=ctx,
    )
    logger.info('Approval email sent to %s (number=%s)',
                member.user.email, member.membership_number)


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def send_rejection_email(member_id):
    member = Member.objects.get(pk=member_id)
    ctx = {
        'member': member,
        'site_name': settings.SITE_NAME_AR,
        'reason': member.rejection_reason,
    }
    _send_html_email(
        subject='نتيجة طلب العضوية - رابطة المريخ',
        to_email=member.user.email,
        template_base='rejection',
        context=ctx,
    )
    logger.info('Rejection email sent to %s', member.user.email)
