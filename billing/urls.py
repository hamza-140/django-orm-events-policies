from django.urls import path
from .views import invoice_policy_check, invoice_update

urlpatterns = [
    path("policies/invoices/<int:invoice_id>/can", invoice_policy_check),
    path("invoices/<int:invoice_id>/update", invoice_update),
]
