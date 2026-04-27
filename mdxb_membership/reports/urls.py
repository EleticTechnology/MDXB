from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    # تقارير
    path('members/', views.members_report, name='members_report'),
    path('revenue/', views.revenue_report, name='revenue_report'),
    path('overdue/', views.overdue_report, name='overdue_report'),
    path('accounting/', views.accounting_report, name='accounting_report'),

    # طابور المسؤول المالي
    path('cash-queue/', views.cash_queue, name='cash_queue'),
    path('cash/<int:payment_id>/approve/',
         views.approve_cash_payment, name='approve_cash'),
    path('cash/<int:payment_id>/reject/',
         views.reject_cash_payment, name='reject_cash'),

    # تصدير Excel
    path('export/members/', views.export_members, name='export_members'),
    path('export/invoices/', views.export_invoices, name='export_invoices'),
    path('export/payments/', views.export_payments, name='export_payments'),
    path('export/overdue/', views.export_overdue, name='export_overdue'),
    path('export/revenue/', views.export_revenue, name='export_revenue'),
    path('export/accounting/', views.export_accounting,
         name='export_accounting'),
]
