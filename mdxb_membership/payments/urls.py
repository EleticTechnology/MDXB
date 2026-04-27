from django.urls import path
from . import views, subscription_views as subviews

app_name = 'payments'

urlpatterns = [
    # One-off invoice payment
    path('checkout/<int:invoice_id>/', views.checkout, name='checkout'),
    path('stripe/session/<int:invoice_id>/', views.create_stripe_session,
         name='create_stripe_session'),
    path('stripe/success/<int:invoice_id>/', views.stripe_success,
         name='success'),
    path('stripe/cancel/<int:invoice_id>/', views.stripe_cancel,
         name='cancel'),
    path('cash/<int:invoice_id>/', views.request_cash_payment,
         name='request_cash'),
    path('invoice/<int:invoice_id>/pdf/', views.invoice_pdf,
         name='invoice_pdf'),

    # Subscription (recurring monthly)
    path('subscribe/', subviews.subscribe, name='subscribe'),
    path('subscribe/start/', subviews.start_subscription,
         name='start_subscription'),
    path('subscribe/success/', subviews.subscription_success,
         name='subscription_success'),
    path('subscribe/portal/', subviews.billing_portal,
         name='billing_portal'),
    path('subscription/<int:sub_id>/cancel/',
         subviews.cancel_subscription_view, name='cancel_subscription'),
]
