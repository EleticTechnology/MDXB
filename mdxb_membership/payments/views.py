"""
Payment views.

Flow:
1. Member views unpaid invoice → /payments/checkout/<invoice_id>/
2. Picks Stripe (instant) or Cash (manual approval).
3. Stripe → Stripe Checkout Session → webhook confirms → Payment.confirm().
4. Cash → Payment.objects.create(status=AWAITING_APPROVAL) →
        financial officer marks approved in admin → Payment.confirm().
"""
import json
import logging
import stripe

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import (
    HttpResponse, HttpResponseBadRequest, JsonResponse,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Invoice, Payment

logger = logging.getLogger('mdxb')
stripe.api_key = settings.STRIPE_SECRET_KEY


# ---------------------------------------------------------------------------
# Checkout entry point
# ---------------------------------------------------------------------------
@login_required
def checkout(request, invoice_id):
    invoice = get_object_or_404(
        Invoice, pk=invoice_id, member__user=request.user,
    )
    if invoice.status == Invoice.Status.PAID:
        messages.info(request, 'هذه الفاتورة مدفوعة بالفعل.')
        return redirect('members:dashboard')

    return render(request, 'payments/checkout.html', {
        'invoice': invoice,
        'stripe_pk': settings.STRIPE_PUBLIC_KEY,
    })


# ---------------------------------------------------------------------------
# Stripe checkout session
# ---------------------------------------------------------------------------
@login_required
@require_http_methods(['POST'])
def create_stripe_session(request, invoice_id):
    invoice = get_object_or_404(
        Invoice, pk=invoice_id, member__user=request.user,
    )
    if invoice.status == Invoice.Status.PAID:
        return JsonResponse({'error': 'Already paid'}, status=400)

    success_url = request.build_absolute_uri(
        reverse('payments:success', args=[invoice.pk])
    ) + '?session_id={CHECKOUT_SESSION_ID}'
    cancel_url = request.build_absolute_uri(
        reverse('payments:cancel', args=[invoice.pk])
    )

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': invoice.currency.lower(),
                    'product_data': {
                        'name': invoice.description or 'رسوم العضوية',
                    },
                    'unit_amount': int(invoice.amount * 100),
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=success_url,
            cancel_url=cancel_url,
            customer_email=request.user.email,
            metadata={
                'invoice_id': str(invoice.id),
                'member_id': str(invoice.member_id),
            },
        )
    except stripe.error.StripeError as e:
        logger.exception('Stripe session creation failed')
        return JsonResponse({'error': str(e)}, status=400)

    # Create a pending Payment record
    Payment.objects.create(
        invoice=invoice, member=invoice.member,
        method=Payment.Method.STRIPE,
        status=Payment.Status.PENDING,
        amount=invoice.amount, currency=invoice.currency,
        stripe_payment_intent=session.payment_intent or '',
        notes=f'Stripe Session: {session.id}',
    )

    return JsonResponse({'sessionId': session.id, 'url': session.url})


@login_required
def stripe_success(request, invoice_id):
    invoice = get_object_or_404(
        Invoice, pk=invoice_id, member__user=request.user,
    )
    return render(request, 'payments/success.html', {'invoice': invoice})


@login_required
def stripe_cancel(request, invoice_id):
    invoice = get_object_or_404(
        Invoice, pk=invoice_id, member__user=request.user,
    )
    return render(request, 'payments/cancel.html', {'invoice': invoice})


# ---------------------------------------------------------------------------
# Stripe webhook (the source of truth) — handles one-off + subscriptions
# ---------------------------------------------------------------------------
@csrf_exempt
@require_http_methods(['POST'])
def stripe_webhook(request):
    from .subscription_models import StripeCustomer, Subscription
    from .stripe_service import sync_subscription_from_stripe
    from members.models import Member as _Member
    from datetime import datetime, date
    from decimal import Decimal

    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        logger.warning('Invalid Stripe webhook: %s', e)
        return HttpResponseBadRequest('Invalid signature')

    etype = event['type']
    obj = event['data']['object']
    logger.info('Stripe webhook: %s', etype)

    # --- One-off Checkout Session (for paying a single invoice) ---
    if etype == 'checkout.session.completed':
        invoice_id = (obj.get('metadata') or {}).get('invoice_id')
        mode = obj.get('mode')

        if mode == 'subscription':
            # First subscription payment — Stripe will fire invoice.paid too
            sub_id = obj.get('subscription')
            if sub_id:
                try:
                    stripe_sub = stripe.Subscription.retrieve(sub_id)
                    sync_subscription_from_stripe(stripe_sub)
                except Exception:
                    logger.exception('Failed to sync new subscription')
        elif invoice_id:
            try:
                invoice = Invoice.objects.get(pk=int(invoice_id))
                payment = Payment.objects.filter(
                    invoice=invoice, method=Payment.Method.STRIPE,
                ).order_by('-created_at').first()
                if payment:
                    payment.stripe_payment_intent = obj.get(
                        'payment_intent', '')
                    payment.confirm()
            except Invoice.DoesNotExist:
                logger.error('Invoice %s not found', invoice_id)

    # --- Subscription lifecycle ---
    elif etype in ('customer.subscription.created',
                   'customer.subscription.updated',
                   'customer.subscription.deleted'):
        try:
            sync_subscription_from_stripe(obj)
        except Exception:
            logger.exception('Failed to sync subscription %s', obj.get('id'))

    # --- Recurring invoice paid → create local Invoice + Payment records ---
    elif etype == 'invoice.payment_succeeded':
        sub_id = obj.get('subscription')
        if sub_id:
            local_sub = Subscription.objects.filter(
                stripe_subscription_id=sub_id).first()
            if local_sub:
                from datetime import datetime as _dt
                period_end_ts = obj.get('period_end') or obj.get('lines', {}).get(
                    'data', [{}])[0].get('period', {}).get('end')
                if period_end_ts:
                    period = _dt.fromtimestamp(period_end_ts)
                    year, month = period.year, period.month
                else:
                    today = date.today()
                    year, month = today.year, today.month

                amount = Decimal(obj.get('amount_paid', 0)) / Decimal(100)

                local_invoice, _ = Invoice.get_or_create_monthly(
                    member=local_sub.member, year=year, month=month,
                    amount=amount,
                )
                # Create matching Payment record
                payment, created = Payment.objects.get_or_create(
                    invoice=local_invoice,
                    method=Payment.Method.STRIPE,
                    stripe_payment_intent=obj.get('payment_intent', '') or
                                          obj.get('id', ''),
                    defaults={
                        'member': local_sub.member,
                        'status': Payment.Status.SUCCEEDED,
                        'amount': amount,
                        'currency': obj.get('currency', 'aed').upper(),
                        'notes': f'Stripe Subscription Invoice {obj.get("id")}',
                    },
                )
                if created or payment.status != Payment.Status.SUCCEEDED:
                    payment.status = Payment.Status.SUCCEEDED
                    payment.save()
                    local_invoice.mark_paid()

                    # First successful subscription payment? issue card.
                    if not local_sub.member.initial_payment_done:
                        local_sub.member.initial_payment_done = True
                        local_sub.member.save(
                            update_fields=['initial_payment_done'])
                        from cards.tasks import issue_membership_card
                        issue_membership_card.delay(local_sub.member.id)

    elif etype == 'invoice.payment_failed':
        # Notify the member to update their card
        sub_id = obj.get('subscription')
        if sub_id:
            local_sub = Subscription.objects.filter(
                stripe_subscription_id=sub_id).first()
            if local_sub:
                from .tasks import send_payment_failed_email
                send_payment_failed_email.delay(local_sub.member.id)

    return HttpResponse(status=200)


# ---------------------------------------------------------------------------
# Cash payment request (creates a payment awaiting approval)
# ---------------------------------------------------------------------------
@login_required
@require_http_methods(['POST'])
def request_cash_payment(request, invoice_id):
    invoice = get_object_or_404(
        Invoice, pk=invoice_id, member__user=request.user,
    )
    if invoice.status == Invoice.Status.PAID:
        messages.info(request, 'هذه الفاتورة مدفوعة بالفعل.')
        return redirect('members:dashboard')

    Payment.objects.create(
        invoice=invoice, member=invoice.member,
        method=Payment.Method.CASH,
        status=Payment.Status.AWAITING_APPROVAL,
        amount=invoice.amount, currency=invoice.currency,
        notes=request.POST.get('notes', ''),
    )
    messages.success(
        request,
        'تم إرسال طلب الدفع النقدي. سيتم تأكيده بعد استلام المبلغ من المسؤول المالي.'
    )
    return redirect('members:dashboard')


# ---------------------------------------------------------------------------
# Invoice download (PDF) - lazy import to keep top-level light
# ---------------------------------------------------------------------------
@login_required
def invoice_pdf(request, invoice_id):
    from .pdf import render_invoice_pdf
    invoice = get_object_or_404(
        Invoice, pk=invoice_id, member__user=request.user,
    )
    pdf_bytes = render_invoice_pdf(invoice)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = (
        f'inline; filename="{invoice.invoice_number}.pdf"'
    )
    return response
