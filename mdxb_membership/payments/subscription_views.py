"""Subscription views — start, manage (Customer Portal), cancel."""
import logging

import stripe
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from members.models import Member
from .subscription_models import Subscription
from .stripe_service import (
    create_subscription_checkout, create_billing_portal_session,
    cancel_subscription, sync_subscription_from_stripe,
    get_or_create_customer,
)
from .models import Invoice, Payment

logger = logging.getLogger('mdxb')
stripe.api_key = settings.STRIPE_SECRET_KEY


# ---------------------------------------------------------------------------
# Member-facing views
# ---------------------------------------------------------------------------
@login_required
def subscribe(request):
    """Show subscription page + 'Subscribe' button."""
    member = getattr(request.user, 'member', None)
    if not member or member.status != Member.Status.APPROVED:
        messages.error(request, 'يجب الموافقة على عضويتك أولاً.')
        return redirect('members:dashboard')

    active_sub = member.subscriptions.filter(
        status__in=['active', 'trialing', 'past_due']
    ).first()

    return render(request, 'payments/subscribe.html', {
        'member': member,
        'active_subscription': active_sub,
        'monthly_fee': settings.MONTHLY_FEE_AED,
    })


@login_required
@require_http_methods(['POST'])
def start_subscription(request):
    """Create Checkout Session in 'subscription' mode and redirect."""
    member = getattr(request.user, 'member', None)
    if not member or member.status != Member.Status.APPROVED:
        return redirect('members:dashboard')

    success_url = request.build_absolute_uri(
        reverse('payments:subscription_success'))
    cancel_url = request.build_absolute_uri(reverse('payments:subscribe'))

    try:
        session = create_subscription_checkout(member, success_url, cancel_url)
    except Exception as e:
        logger.exception('Failed to create subscription checkout')
        messages.error(request, f'تعذّر إنشاء الاشتراك: {e}')
        return redirect('payments:subscribe')

    return redirect(session.url)


@login_required
def subscription_success(request):
    return render(request, 'payments/subscription_success.html')


@login_required
def billing_portal(request):
    """Redirect to Stripe Customer Portal — manage card / cancel."""
    member = getattr(request.user, 'member', None)
    if not member:
        return redirect('members:dashboard')
    return_url = request.build_absolute_uri(reverse('members:dashboard'))
    try:
        portal = create_billing_portal_session(member, return_url)
    except Exception as e:
        messages.error(request, f'تعذّر فتح بوابة الفوترة: {e}')
        return redirect('members:dashboard')
    return redirect(portal.url)


@login_required
@require_http_methods(['POST'])
def cancel_subscription_view(request, sub_id):
    sub = get_object_or_404(Subscription, pk=sub_id, member__user=request.user)
    at_period_end = request.POST.get('immediately') != '1'
    try:
        cancel_subscription(sub, at_period_end=at_period_end)
        if at_period_end:
            messages.info(request, 'سيتم إيقاف الاشتراك في نهاية الفترة الحالية.')
        else:
            messages.warning(request, 'تم إلغاء الاشتراك فوراً.')
    except Exception as e:
        messages.error(request, f'تعذّر إلغاء الاشتراك: {e}')
    return redirect('members:dashboard')
