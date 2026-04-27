from django.conf import settings


def site_settings(request):
    """Expose site-wide settings to templates."""
    return {
        'SITE_NAME_AR': settings.SITE_NAME_AR,
        'SITE_NAME_EN': settings.SITE_NAME_EN,
        'SITE_URL': settings.SITE_URL,
        'MONTHLY_FEE_AED': settings.MONTHLY_FEE_AED,
    }
