"""
REST API views — used by the web frontend's AJAX calls and (future)
mobile app. JWT-authenticated.
"""
import stripe

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status, generics, permissions, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework_simplejwt.views import TokenObtainPairView

from members.models import Member, MembershipDocument
from members.tasks import send_submission_received_email
from payments.models import Invoice, Payment
from payments.subscription_models import Subscription
from payments.stripe_service import (
    create_subscription_checkout, create_billing_portal_session,
    cancel_subscription as cancel_sub_helper,
)
from cards.models import MembershipCard
from .serializers import (
    MemberSerializer, MemberRegistrationSerializer,
    MembershipDocumentSerializer, InvoiceSerializer,
    PaymentSerializer, MembershipCardSerializer,
    SubscriptionSerializer,
)

stripe.api_key = settings.STRIPE_SECRET_KEY


class CustomTokenObtainPairView(TokenObtainPairView):
    """POST /api/v1/auth/token/  {email, password} → access + refresh."""
    pass


class MemberRegisterView(generics.CreateAPIView):
    serializer_class = MemberRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        member = s.save()
        return Response({
            'member_id': member.id,
            'message': 'تم التسجيل، رفع المستندات الآن.',
        }, status=status.HTTP_201_CREATED)


class MeView(APIView):
    def get(self, request):
        member = getattr(request.user, 'member', None)
        if not member:
            return Response({'detail': 'No member profile'}, status=404)
        return Response(MemberSerializer(member,
                                         context={'request': request}).data)


class DocumentUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        member = getattr(request.user, 'member', None)
        if not member:
            return Response({'detail': 'No member profile'}, status=404)

        doc_type = request.data.get('doc_type')
        f = request.FILES.get('file')
        if not doc_type or not f:
            return Response({'detail': 'doc_type and file required'},
                            status=400)
        if doc_type not in [d.value for d in MembershipDocument.DocType]:
            return Response({'detail': 'invalid doc_type'}, status=400)

        from members.models import validate_document_file
        try:
            validate_document_file(f)
        except Exception as e:
            return Response({'detail': str(e)}, status=400)

        doc, created = MembershipDocument.objects.update_or_create(
            member=member, doc_type=doc_type,
            defaults={'file': f},
        )
        if member.has_required_documents():
            send_submission_received_email.delay(member.id)

        return Response(MembershipDocumentSerializer(
            doc, context={'request': request}).data,
            status=201 if created else 200)


class InvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InvoiceSerializer

    def get_queryset(self):
        return Invoice.objects.filter(member__user=self.request.user)

    @action(detail=True, methods=['post'])
    def stripe_session(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status == Invoice.Status.PAID:
            return Response({'detail': 'Already paid'}, status=400)

        site = settings.SITE_URL
        try:
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': invoice.currency.lower(),
                        'product_data': {'name': invoice.description},
                        'unit_amount': int(invoice.amount * 100),
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=f'{site}/payments/stripe/success/{invoice.id}/?session_id={{CHECKOUT_SESSION_ID}}',
                cancel_url=f'{site}/payments/stripe/cancel/{invoice.id}/',
                customer_email=request.user.email,
                metadata={'invoice_id': str(invoice.id),
                          'member_id': str(invoice.member_id)},
            )
        except stripe.error.StripeError as e:
            return Response({'detail': str(e)}, status=400)

        Payment.objects.create(
            invoice=invoice, member=invoice.member,
            method=Payment.Method.STRIPE,
            status=Payment.Status.PENDING,
            amount=invoice.amount, currency=invoice.currency,
            notes=f'Stripe Session: {session.id}',
        )
        return Response({'session_id': session.id, 'url': session.url})

    @action(detail=True, methods=['post'])
    def cash_request(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status == Invoice.Status.PAID:
            return Response({'detail': 'Already paid'}, status=400)
        Payment.objects.create(
            invoice=invoice, member=invoice.member,
            method=Payment.Method.CASH,
            status=Payment.Status.AWAITING_APPROVAL,
            amount=invoice.amount, currency=invoice.currency,
            notes=request.data.get('notes', ''),
        )
        return Response({'detail': 'تم إرسال طلب الدفع النقدي للمراجعة.'})


class PaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return Payment.objects.filter(member__user=self.request.user)


class CardListView(generics.ListAPIView):
    serializer_class = MembershipCardSerializer

    def get_queryset(self):
        return MembershipCard.objects.filter(member__user=self.request.user)


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def public_verify(request, membership_number):
    try:
        member = Member.objects.get(membership_number=membership_number)
    except Member.DoesNotExist:
        return Response({'found': False}, status=404)
    card = member.cards.filter(status=MembershipCard.Status.ACTIVE).first()
    return Response({
        'found': True,
        'name_ar': member.full_name_ar,
        'name_en': member.full_name_en,
        'membership_number': member.membership_number,
        'is_valid': bool(card and card.is_valid),
        'expires_at': card.expires_at if card else None,
    })


class DashboardSummaryView(APIView):
    def get(self, request):
        member = getattr(request.user, 'member', None)
        if not member:
            return Response({'detail': 'No member profile'}, status=404)

        unpaid = member.invoices.filter(
            status=Invoice.Status.UNPAID).order_by('due_date')
        active_card = member.cards.filter(
            status=MembershipCard.Status.ACTIVE).first()
        active_sub = member.subscriptions.filter(
            status__in=['active', 'trialing', 'past_due']
        ).first()

        return Response({
            'member': MemberSerializer(member,
                                       context={'request': request}).data,
            'unpaid_invoices': InvoiceSerializer(unpaid, many=True).data,
            'next_due': unpaid.first().due_date if unpaid.exists() else None,
            'total_due': sum(i.amount for i in unpaid),
            'active_card': (MembershipCardSerializer(
                active_card, context={'request': request}).data
                if active_card else None),
            'active_subscription': (SubscriptionSerializer(active_sub).data
                                    if active_sub else None),
        })


class SubscriptionListView(generics.ListAPIView):
    serializer_class = SubscriptionSerializer

    def get_queryset(self):
        return Subscription.objects.filter(member__user=self.request.user)


class StartSubscriptionView(APIView):
    def post(self, request):
        member = getattr(request.user, 'member', None)
        if not member or member.status != Member.Status.APPROVED:
            return Response({'detail': 'Membership not approved'}, status=403)

        success_url = request.data.get(
            'success_url') or f'{settings.SITE_URL}/payments/subscribe/success/'
        cancel_url = request.data.get(
            'cancel_url') or f'{settings.SITE_URL}/payments/subscribe/'

        try:
            session = create_subscription_checkout(
                member, success_url, cancel_url)
        except Exception as e:
            return Response({'detail': str(e)}, status=400)
        return Response({'url': session.url, 'session_id': session.id})


class BillingPortalView(APIView):
    def post(self, request):
        member = getattr(request.user, 'member', None)
        if not member:
            return Response({'detail': 'No member profile'}, status=404)
        return_url = request.data.get(
            'return_url') or f'{settings.SITE_URL}/dashboard/'
        try:
            portal = create_billing_portal_session(member, return_url)
        except Exception as e:
            return Response({'detail': str(e)}, status=400)
        return Response({'url': portal.url})


class CancelSubscriptionView(APIView):
    def post(self, request, pk):
        sub = get_object_or_404(
            Subscription, pk=pk, member__user=request.user)
        at_period_end = bool(request.data.get('at_period_end', True))
        try:
            cancel_sub_helper(sub, at_period_end=at_period_end)
        except Exception as e:
            return Response({'detail': str(e)}, status=400)
        sub.refresh_from_db()
        return Response(SubscriptionSerializer(sub).data)
