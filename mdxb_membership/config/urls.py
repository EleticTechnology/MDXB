"""URL configuration for MDXB Membership."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from django.views.generic import RedirectView

# Custom admin branding
admin.site.site_header = 'إدارة رابطة المريخ - دبي والإمارات الشمالية'
admin.site.site_title = 'MDXB Membership Admin'
admin.site.index_title = 'لوحة التحكم'

urlpatterns = [
    # Language switching
    path('i18n/', include('django.conf.urls.i18n')),

    # API for mobile app (no language prefix)
    path('api/v1/', include('api.urls')),

    # Stripe webhook (must be outside i18n_patterns)
    path('payments/webhook/stripe/',
         include(('payments.webhook_urls', 'webhooks'))),

    # Translation tool (admins only)
    path('rosetta/', include('rosetta.urls')),
]

# Localized URLs (with /ar/ or /en/ prefix)
urlpatterns += i18n_patterns(
    path('', include('members.urls')),
    path('payments/', include('payments.urls')),
    path('cards/', include('cards.urls')),
    # Reports must be BEFORE admin to take precedence over /admin/...
    path('admin/reports/', include('reports.urls')),
    path('admin/', admin.site.urls),
    prefix_default_language=True,
)

# Root redirect
urlpatterns += [
    path('robots.txt', RedirectView.as_view(url='/static/robots.txt')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

handler404 = 'members.views.error_404'
handler500 = 'members.views.error_500'
