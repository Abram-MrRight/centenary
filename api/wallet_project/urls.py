from django.contrib import admin
from django.urls import path, include
from wallet_api import views as wallet_views  # import views from wallet_api

urlpatterns = [
    path('', wallet_views.api_root, name='api-root'),
    path('admin/', admin.site.urls),
    path('wallet_api/', include('wallet_api.urls')),   # include all wallet_api URLs
]
