from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/generate/', views.generate_monthly_invoices, name='generate_invoices'),
    path('invoices/export/', views.export_invoices_csv, name='export_invoices_csv'),
    path('invoices/<int:invoice_id>/pay/', views.record_payment, name='record_payment'),
    path('invoices/<int:invoice_id>/receipt/', views.invoice_receipt, name='invoice_receipt'),

    path('payrolls/', views.payroll_list, name='payroll_list'),
    path('payrolls/generate/', views.generate_payroll_view, name='generate_payroll'),
    path('payrolls/<int:payroll_id>/status/', views.update_payroll_status, name='update_payroll_status'),
    path('my-income/', views.teacher_income_portal, name='my_income'),
    path('my-invoices/', views.my_invoices, name='my_invoices'),

    path('dashboard/', views.finance_dashboard, name='dashboard'),
]