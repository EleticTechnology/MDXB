"""Card views: download, public verification."""
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render

from .models import MembershipCard
from members.models import Member


@login_required
def download_card_pdf(request, card_id):
    card = get_object_or_404(
        MembershipCard, pk=card_id, member__user=request.user
    )
    if not card.pdf_file:
        raise Http404
    return FileResponse(card.pdf_file.open('rb'),
                        as_attachment=True,
                        filename=f'{card.serial}.pdf')


def verify_card(request, membership_number):
    """
    Public endpoint: shows whether a member has an active card.
    Triggered by scanning the QR on the back of the card.
    """
    try:
        member = Member.objects.get(membership_number=membership_number)
    except Member.DoesNotExist:
        return render(request, 'cards/verify.html', {'found': False})

    active_card = member.cards.filter(
        status=MembershipCard.Status.ACTIVE
    ).first()
    return render(request, 'cards/verify.html', {
        'found': True,
        'member': member,
        'card': active_card,
        'is_valid': bool(active_card and active_card.is_valid),
    })
