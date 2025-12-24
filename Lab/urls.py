from django.contrib import admin
from django.urls import path, include
from debug_toolbar.toolbar import debug_toolbar_urls

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('users.urls')),
    path('', include('orders.urls')),
    path('', include('eventing.urls')),
    path('', include('billing.urls')),
] + debug_toolbar_urls()
