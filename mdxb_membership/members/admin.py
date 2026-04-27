"""
Admin: review applications, approve/reject, manage members.
"""
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _, gettext

from .models import (
    User, Member, MembershipDocument, MembershipStatusLog,
)


# ---------------------------------------------------------------------------
# Custom user
# ---------------------------------------------------------------------------
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ['email']
    list_display = ['email', 'is_staff', 'is_active', 'date_joined']
    list_filter = ['is_staff', 'is_active']
    search_fields = ['email']
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('الصلاحيات'), {'fields': ('is_active', 'is_staff', 'is_superuser',
                                       'groups', 'user_permissions')}),
        (_('التواريخ'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'is_staff'),
        }),
    )


# ---------------------------------------------------------------------------
# Inline documents
# ---------------------------------------------------------------------------
class MembershipDocumentInline(admin.TabularInline):
    model = MembershipDocument
    extra = 0
    readonly_fields = ['preview', 'uploaded_at']
    fields = ['doc_type', 'file', 'preview', 'uploaded_at']

    def preview(self, obj):
        if not obj.file:
            return '-'
        if obj.file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
            return format_html(
                '<a href="{0}" target="_blank">'
                '<img src="{0}" style="max-height:80px;border:1px solid #ddd"/>'
                '</a>', obj.file.url
            )
        return format_html('<a href="{}" target="_blank">عرض الملف</a>',
                           obj.file.url)


class StatusLogInline(admin.TabularInline):
    model = MembershipStatusLog
    extra = 0
    readonly_fields = ['action', 'performed_by', 'notes', 'created_at']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


# ---------------------------------------------------------------------------
# Member admin — the main approval workflow
# ---------------------------------------------------------------------------
@admin.action(description=_('الموافقة على الأعضاء المختارين'))
def approve_members(modeladmin, request, queryset):
    count = 0
    for member in queryset.filter(status=Member.Status.PENDING):
        member.approve(by_user=request.user)
        count += 1
    messages.success(request,
                     _('تمت الموافقة على %(n)d عضو') % {'n': count})


@admin.action(description=_('رفض الأعضاء المختارين'))
def reject_members(modeladmin, request, queryset):
    count = 0
    for member in queryset.filter(status=Member.Status.PENDING):
        member.reject(by_user=request.user,
                      reason=gettext('تم الرفض من خلال الإجراءات المجمعة'))
        count += 1
    messages.warning(request,
                     _('تم رفض %(n)d طلب') % {'n': count})


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = [
        'membership_number_display', 'full_name_ar', 'phone_display',
        'emirates_id', 'status_badge', 'submitted_at',
        'documents_count', 'action_buttons',
    ]
    list_filter = ['status', 'submitted_at']
    search_fields = ['full_name_ar', 'full_name_en', 'membership_number',
                     'emirates_id', 'passport_number', 'user__email',
                     'phone']
    date_hierarchy = 'submitted_at'
    readonly_fields = ['membership_number', 'submitted_at', 'reviewed_at',
                       'reviewed_by', 'created_at', 'updated_at']
    inlines = [MembershipDocumentInline, StatusLogInline]
    actions = [approve_members, reject_members]
    list_per_page = 25

    fieldsets = (
        (_('بيانات العضو'), {
            'fields': ('user', 'full_name_ar', 'full_name_en',
                       'date_of_birth', 'address', 'occupation', 'phone'),
        }),
        (_('الوثائق الرسمية'), {
            'fields': ('passport_number', 'emirates_id'),
        }),
        (_('حالة العضوية'), {
            'fields': ('status', 'membership_number',
                       'rejection_reason',
                       'profile_completed', 'initial_payment_done'),
        }),
        (_('المراجعة'), {
            'fields': ('submitted_at', 'reviewed_at', 'reviewed_by'),
        }),
    )

    # ----- Display helpers -----
    def membership_number_display(self, obj):
        return obj.membership_number or '—'
    membership_number_display.short_description = _('رقم العضوية')
    membership_number_display.admin_order_field = 'membership_number'

    def phone_display(self, obj):
        return str(obj.phone) if obj.phone else '—'
    phone_display.short_description = _('الهاتف')

    def status_badge(self, obj):
        colors = {
            'pending': '#f0ad4e',
            'approved': '#5cb85c',
            'rejected': '#d9534f',
            'suspended': '#777',
            'expired': '#999',
        }
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;'
            'border-radius:3px;font-size:11px">{}</span>',
            colors.get(obj.status, '#999'), obj.get_status_display()
        )
    status_badge.short_description = _('الحالة')

    def documents_count(self, obj):
        n = obj.documents.count()
        if n == 5:
            return format_html('<span style="color:green">✔ {}</span>', n)
        return format_html('<span style="color:#c00">{}</span>', n)
    documents_count.short_description = _('وثائق')

    def action_buttons(self, obj):
        if obj.status == 'pending':
            url_a = reverse('admin:members_member_approve', args=[obj.pk])
            url_r = reverse('admin:members_member_reject', args=[obj.pk])
            return format_html(
                '<a class="button" style="background:#5cb85c;color:white;'
                'padding:4px 8px;border-radius:3px;text-decoration:none" '
                'href="{}">موافقة</a> '
                '<a class="button" style="background:#d9534f;color:white;'
                'padding:4px 8px;border-radius:3px;text-decoration:none" '
                'href="{}">رفض</a>', url_a, url_r,
            )
        return '-'
    action_buttons.short_description = _('إجراء')

    # ----- Custom URLs for approve/reject -----
    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('<int:pk>/approve/', self.admin_site.admin_view(
                self.approve_view), name='members_member_approve'),
            path('<int:pk>/reject/', self.admin_site.admin_view(
                self.reject_view), name='members_member_reject'),
        ]
        return custom + urls

    def approve_view(self, request, pk):
        member = Member.objects.get(pk=pk)
        if not member.has_required_documents():
            messages.error(request, _('لا يمكن الموافقة - الوثائق غير مكتملة'))
            return redirect('admin:members_member_change', pk)
        member.approve(by_user=request.user)
        messages.success(
            request,
            _('تمت الموافقة. رقم العضوية: %(n)s') %
            {'n': member.membership_number}
        )
        return redirect('admin:members_member_change', pk)

    def reject_view(self, request, pk):
        member = Member.objects.get(pk=pk)
        if request.method == 'POST':
            reason = request.POST.get('reason', '')
            member.reject(by_user=request.user, reason=reason)
            messages.warning(request, _('تم رفض الطلب وإرسال إشعار للعضو'))
            return redirect('admin:members_member_change', pk)
        return render(request, 'admin/members/reject_form.html',
                      {'member': member})


@admin.register(MembershipDocument)
class MembershipDocumentAdmin(admin.ModelAdmin):
    list_display = ['member', 'doc_type', 'uploaded_at']
    list_filter = ['doc_type']
    search_fields = ['member__full_name_ar', 'member__membership_number']


@admin.register(MembershipStatusLog)
class MembershipStatusLogAdmin(admin.ModelAdmin):
    list_display = ['member', 'action', 'performed_by', 'created_at']
    list_filter = ['action']
    search_fields = ['member__full_name_ar', 'member__membership_number']
    readonly_fields = [f.name for f in MembershipStatusLog._meta.fields]

    def has_add_permission(self, request):
        return False
