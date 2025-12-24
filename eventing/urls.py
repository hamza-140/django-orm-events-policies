from django.urls import path
from .views import audit_logs

urlpatterns = [
    path('audit-logs', audit_logs),
]
