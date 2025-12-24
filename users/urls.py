from django.urls import path
from .views import CompareUserView

urlpatterns = [
    path('compare/users/<int:user_id>/', CompareUserView.as_view()),
]
