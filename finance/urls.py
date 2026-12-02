from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/generate/', views.generate_monthly_invoices, name='generate_invoices'),
    path('invoices/<int:invoice_id>/pay/', views.record_payment, name='record_payment'),
]