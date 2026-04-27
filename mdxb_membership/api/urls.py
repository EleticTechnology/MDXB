from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenRefreshView, TokenVerifyView,
)
from . import views

router = DefaultRouter()
router.register('invoices', views.InvoiceViewSet, basename='invoice')

urlpatterns = [
    # Auth
    path('auth/token/', views.CustomTokenObtainPairView.as_view(),
         name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='token_verify'),

    # Registration
    path('register/', views.MemberRegisterView.as_view(), name='register'),

    # Self-service
    path('me/', views.MeView.as_view(), name='me'),
    path('me/documents/', views.DocumentUploadView.as_view(),
         name='me_documents'),
    path('dashboard/', views.DashboardSummaryView.as_view(),
         name='dashboard_summary'),

    # Cards
    path('cards/', views.CardListView.as_view(), name='cards'),
    path('cards/verify/<str:membership_number>/', views.public_verify,
         name='public_verify'),

    # Payments
    path('payments/', views.PaymentListView.as_view(), name='payments'),

    # Subscriptions
    path('subscriptions/', views.SubscriptionListView.as_view(),
         name='subscriptions'),
    path('subscriptions/start/', views.StartSubscriptionView.as_view(),
         name='subscriptions_start'),
    path('subscriptions/portal/', views.BillingPortalView.as_view(),
         name='billing_portal'),
    path('subscriptions/<int:pk>/cancel/',
         views.CancelSubscriptionView.as_view(), name='cancel_subscription'),

    # Invoices viewset
    path('', include(router.urls)),
]
