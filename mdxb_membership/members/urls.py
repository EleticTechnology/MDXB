from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import LoginForm, CustomPasswordResetForm

app_name = 'members'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),

    # Registration flow
    path('register/', views.RegistrationView.as_view(), name='register'),
    path('register/documents/', views.upload_documents,
         name='upload_documents'),
    path('register/status/', views.application_status,
         name='application_status'),

    # Authentication
    path('login/', auth_views.LoginView.as_view(
        template_name='members/login.html',
        authentication_form=LoginForm,
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Password reset
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='registration/password_reset.html',
        email_template_name='emails/password_reset_email.html',
        subject_template_name='emails/password_reset_subject.txt',
        form_class=CustomPasswordResetForm,
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='registration/password_reset_done.html',
    ), name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='registration/password_reset_confirm.html',
         ), name='password_reset_confirm'),
    path('password-reset/complete/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='registration/password_reset_complete.html',
         ), name='password_reset_complete'),

    # Dashboard
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
]
