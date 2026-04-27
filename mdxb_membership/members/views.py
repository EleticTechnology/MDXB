"""Views: registration, login, dashboard, profile completion."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext as _
from django.views.generic import TemplateView, FormView, DetailView

from .forms import RegistrationForm, DocumentUploadForm, LoginForm
from .models import Member, MembershipDocument
from .tasks import send_submission_received_email


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------
class HomeView(TemplateView):
    template_name = 'members/home.html'


class RegistrationView(FormView):
    """Step 1: collect personal data + create user."""
    template_name = 'members/register.html'
    form_class = RegistrationForm
    success_url = reverse_lazy('members:upload_documents')

    @transaction.atomic
    def form_valid(self, form):
        member = form.save()
        login(self.request, member.user)
        messages.success(
            self.request,
            _('تم تسجيل بياناتك. الرجاء رفع المستندات لإكمال الطلب.')
        )
        return super().form_valid(form)


@login_required
def upload_documents(request):
    """Step 2: upload the 5 required documents, then submit for review."""
    member = getattr(request.user, 'member', None)
    if member is None:
        messages.error(request, _('لا يوجد ملف عضوية لهذا الحساب'))
        return redirect('members:home')

    if member.status == Member.Status.APPROVED:
        return redirect('members:dashboard')

    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            form.save(member)
            # If all 5 docs are now present, send confirmation email
            if member.has_required_documents():
                if member.status != Member.Status.PENDING:
                    member.status = Member.Status.PENDING
                    member.save(update_fields=['status'])
                send_submission_received_email.delay(member.id)
                messages.success(
                    request,
                    _('تم استلام مستنداتك. ستراجعها الإدارة وسنوافيك بالنتيجة عبر البريد الإلكتروني.')
                )
                return redirect('members:application_status')
            else:
                messages.warning(request, _('الرجاء رفع جميع المستندات المطلوبة'))
    else:
        form = DocumentUploadForm()

    existing = {d.doc_type: d for d in member.documents.all()}
    return render(request, 'members/upload_documents.html', {
        'form': form,
        'member': member,
        'existing_documents': existing,
        'doc_types': MembershipDocument.DocType,
    })


@login_required
def application_status(request):
    member = getattr(request.user, 'member', None)
    if member is None:
        return redirect('members:home')
    return render(request, 'members/application_status.html', {'member': member})


# ---------------------------------------------------------------------------
# Authenticated dashboard
# ---------------------------------------------------------------------------
class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'members/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        member = getattr(self.request.user, 'member', None)
        ctx['member'] = member

        if member:
            from payments.models import Invoice
            from payments.subscription_models import Subscription
            from cards.models import MembershipCard

            ctx['active_card'] = member.cards.filter(
                status=MembershipCard.Status.ACTIVE
            ).first()
            ctx['unpaid_invoices'] = member.invoices.filter(
                status=Invoice.Status.UNPAID
            ).order_by('due_date')
            ctx['recent_payments'] = member.payments.order_by('-created_at')[:5]
            ctx['next_invoice'] = member.invoices.filter(
                status=Invoice.Status.UNPAID
            ).order_by('due_date').first()
            ctx['total_paid'] = sum(
                p.amount for p in member.payments.filter(status='succeeded')
            )
            ctx['total_due'] = sum(
                i.amount for i in ctx['unpaid_invoices']
            )
            ctx['active_subscription'] = member.subscriptions.filter(
                status__in=['active', 'trialing', 'past_due']
            ).first()
        return ctx


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
def error_404(request, exception=None):
    return render(request, 'members/404.html', status=404)


def error_500(request):
    return render(request, 'members/500.html', status=500)
