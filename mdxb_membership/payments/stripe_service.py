"""
Stripe service helpers — wraps the Stripe API.

Use these from views/tasks instead of calling stripe directly,
so retry/error handling stays in one place.
"""
import logging
import stripe

from django.conf import settings
from django.utils import timezone
from datetime import datetime

from .subscription_models import StripeCustomer, Subscription

logger = logging.getLogger('mdxb')
stripe.api_key = settings.STRIPE_SECRET_KEY


def get_or_create_customer(member):
    """Ensure a Stripe Customer exists for this member."""
    sc = StripeCustomer.objects.filter(member=member).first()
    if sc:
        return sc
    customer = stripe.Customer.create(
        email=member.user.email,
        name=member.full_name_ar,
        phone=str(member.phone) if member.phone else None,
        metadata={
            'member_id': member.id,
            'membership_number': member.membership_number or '',
        },
    )
    sc = StripeCustomer.objects.create(
        member=member, stripe_customer_id=customer.id,
    )
    logger.info('Created Stripe Customer %s for member %s',
                customer.id, member.id)
    return sc


def create_subscription_checkout(member, success_url, cancel_url):
    """
    Create a Stripe Checkout Session in 'subscription' mode.
    Requires settings.STRIPE_MONTHLY_PRICE_ID to be set (the recurring price).
    """
    sc = get_or_create_customer(member)
    price_id = settings.STRIPE_MONTHLY_PRICE_ID
    if not price_id:
        raise RuntimeError(
            'STRIPE_MONTHLY_PRICE_ID not configured. '
            'Create a recurring price in Stripe and add it to .env'
        )

    session = stripe.checkout.Session.create(
        mode='subscription',
        customer=sc.stripe_customer_id,
        line_items=[{'price': price_id, 'quantity': 1}],
        success_url=success_url + '?session_id={CHECKOUT_SESSION_ID}',
        cancel_url=cancel_url,
        allow_promotion_codes=True,
        metadata={
            'member_id': member.id,
            'membership_number': member.membership_number or '',
        },
        subscription_data={
            'metadata': {
                'member_id': member.id,
                'membership_number': member.membership_number or '',
            },
        },
    )
    return session


def create_billing_portal_session(member, return_url):
    """Stripe Customer Portal — lets member update card / cancel sub."""
    sc = get_or_create_customer(member)
    portal = stripe.billing_portal.Session.create(
        customer=sc.stripe_customer_id,
        return_url=return_url,
    )
    return portal


def cancel_subscription(subscription, at_period_end=True):
    """Cancel a subscription (immediately or at period end)."""
    stripe_sub = stripe.Subscription.modify(
        subscription.stripe_subscription_id,
        cancel_at_period_end=at_period_end,
    ) if at_period_end else stripe.Subscription.delete(
        subscription.stripe_subscription_id,
    )
    sync_subscription_from_stripe(stripe_sub, subscription.member)
    return stripe_sub


def _ts_to_dt(ts):
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def sync_subscription_from_stripe(stripe_sub, member=None):
    """
    Create-or-update local Subscription from a stripe.Subscription dict.
    Called from webhook handlers.
    """
    sub_id = stripe_sub['id'] if isinstance(stripe_sub, dict) else stripe_sub.id

    if member is None:
        # Look up from existing Subscription or from Stripe Customer
        existing = Subscription.objects.filter(
            stripe_subscription_id=sub_id).first()
        if existing:
            member = existing.member
        else:
            customer_id = (stripe_sub.get('customer') if isinstance(stripe_sub, dict)
                           else stripe_sub.customer)
            sc = StripeCustomer.objects.filter(
                stripe_customer_id=customer_id).first()
            if not sc:
                logger.warning('No member found for sub %s', sub_id)
                return None
            member = sc.member

    data = stripe_sub if isinstance(stripe_sub, dict) else stripe_sub.to_dict()
    items = data.get('items', {}).get('data', [])
    price_id = items[0]['price']['id'] if items else ''

    sub, _created = Subscription.objects.update_or_create(
        stripe_subscription_id=sub_id,
        defaults={
            'member': member,
            'stripe_price_id': price_id,
            'status': data.get('status', ''),
            'current_period_start': _ts_to_dt(data.get('current_period_start')),
            'current_period_end': _ts_to_dt(data.get('current_period_end')),
            'cancel_at_period_end': bool(data.get('cancel_at_period_end')),
            'canceled_at': _ts_to_dt(data.get('canceled_at')),
            'started_at': _ts_to_dt(data.get('start_date')),
            'ended_at': _ts_to_dt(data.get('ended_at')),
        },
    )
    return sub
