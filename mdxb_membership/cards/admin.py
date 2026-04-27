from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import MembershipCard


@admin.register(MembershipCard)
class MembershipCardAdmin(admin.ModelAdmin):
    list_display = ['serial', 'member', 'issued_at', 'expires_at',
                    'status_badge', 'sent_by_email', 'preview']
    list_filter = ['status', 'issued_at']
    search_fields = ['serial', 'member__full_name_ar',
                     'member__membership_number']
    readonly_fields = ['preview_large', 'qr_data', 'created_at',
                       'updated_at', 'email_sent_at']

    def status_badge(self, obj):
        colors = {'active': '#5cb85c', 'expired': '#999', 'revoked': '#d9534f'}
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;'
            'border-radius:3px;font-size:11px">{}</span>',
            colors.get(obj.status, '#999'), obj.get_status_display()
        )
    status_badge.short_description = _('الحالة')

    def preview(self, obj):
        if obj.front_image:
            return format_html(
                '<img src="{}" style="height:50px;border:1px solid #ccc"/>',
                obj.front_image.url
            )
        return '-'

    def preview_large(self, obj):
        html = ''
        if obj.front_image:
            html += f'<img src="{obj.front_image.url}" style="max-width:400px;border:1px solid #ccc;margin:5px"/>'
        if obj.back_image:
            html += f'<img src="{obj.back_image.url}" style="max-width:400px;border:1px solid #ccc;margin:5px"/>'
        return format_html(html) if html else '-'
    preview_large.short_description = _('معاينة البطاقة')
