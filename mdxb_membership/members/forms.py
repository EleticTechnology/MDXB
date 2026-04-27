"""Forms for member registration and profile completion."""
import re
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm, UserCreationForm, PasswordResetForm,
)
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import Member, MembershipDocument

User = get_user_model()

EMIRATES_ID_RE = re.compile(r'^784-?\d{4}-?\d{7}-?\d$')


class RegistrationForm(forms.ModelForm):
    """Public registration form — collects all member data + creates user."""

    email = forms.EmailField(label=_('البريد الإلكتروني'))
    password1 = forms.CharField(label=_('كلمة المرور'),
                                widget=forms.PasswordInput,
                                min_length=8)
    password2 = forms.CharField(label=_('تأكيد كلمة المرور'),
                                widget=forms.PasswordInput)
    accept_terms = forms.BooleanField(
        label=_('أوافق على شروط وأحكام الرابطة'),
        required=True,
    )

    class Meta:
        model = Member
        fields = [
            'full_name_ar', 'full_name_en',
            'date_of_birth', 'address', 'occupation',
            'phone', 'passport_number', 'emirates_id',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    # ----- Field-level validation -----
    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        if User.objects.filter(email=email).exists():
            raise ValidationError(_('هذا البريد الإلكتروني مستخدم بالفعل'))
        return email

    def clean_emirates_id(self):
        eid = self.cleaned_data['emirates_id'].strip()
        if not EMIRATES_ID_RE.match(eid):
            raise ValidationError(
                _('صيغة الهوية الإماراتية غير صحيحة. مثال: 784-1990-1234567-1')
            )
        # normalize
        eid = re.sub(r'-', '', eid)
        eid = f'{eid[:3]}-{eid[3:7]}-{eid[7:14]}-{eid[14:]}'
        if Member.objects.filter(emirates_id=eid).exists():
            raise ValidationError(_('هذه الهوية الإماراتية مسجلة بالفعل'))
        return eid

    def clean_passport_number(self):
        pp = self.cleaned_data['passport_number'].strip().upper()
        if Member.objects.filter(passport_number=pp).exists():
            raise ValidationError(_('رقم الجواز هذا مسجل بالفعل'))
        return pp

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', _('كلمتا المرور غير متطابقتين'))
        return cleaned

    def save(self, commit=True):
        # Create user first
        user = User.objects.create_user(
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password1'],
            is_active=True,
        )
        member = super().save(commit=False)
        member.user = user
        if commit:
            member.save()
        return member


class DocumentUploadForm(forms.Form):
    """Five required document fields uploaded together."""
    photo = forms.FileField(label=_('صورة شخصية'))
    passport = forms.FileField(label=_('الجواز'))
    id_front = forms.FileField(label=_('الهوية الإماراتية - الوجه'))
    id_back = forms.FileField(label=_('الهوية الإماراتية - الخلف'))
    residence = forms.FileField(label=_('الإقامة'))

    DOC_FIELD_MAP = {
        'photo': MembershipDocument.DocType.PHOTO,
        'passport': MembershipDocument.DocType.PASSPORT,
        'id_front': MembershipDocument.DocType.ID_FRONT,
        'id_back': MembershipDocument.DocType.ID_BACK,
        'residence': MembershipDocument.DocType.RESIDENCE,
    }

    def save(self, member):
        from .models import validate_document_file
        for field_name, doc_type in self.DOC_FIELD_MAP.items():
            f = self.cleaned_data.get(field_name)
            if not f:
                continue
            validate_document_file(f)
            MembershipDocument.objects.update_or_create(
                member=member, doc_type=doc_type,
                defaults={'file': f},
            )


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label=_('البريد الإلكتروني'))


class CustomPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(label=_('البريد الإلكتروني'))
