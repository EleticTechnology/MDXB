from django.urls import path
from . import views

app_name = 'cards'

urlpatterns = [
    path('<int:card_id>/pdf/', views.download_card_pdf, name='download_pdf'),
    path('verify/<str:membership_number>/', views.verify_card, name='verify'),
]
