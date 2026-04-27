"""Webhook URLs (no language prefix)."""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.stripe_webhook, name='stripe_webhook'),
]
