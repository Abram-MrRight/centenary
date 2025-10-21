from django.urls import path
from . import views

urlpatterns = [
    # path('auth/token/', views.get_token, name='get-token'),
    # # path('validate-voucher/', views.validate_voucher, name='validate-voucher'),
    # # path('redeem-voucher/', views.redeem_voucher, name='redeem-voucher'),

    # path('generate_api_key', views.generate_api_key, name='generate_api_key'),
    # path('validate_voucher', views.validate_voucher, name='validate_voucher'),
    # path('redeem_voucher', views.redeem_voucher, name='redeem_voucher'),

    path('', views.api_root),
    path('auth/token/', views.get_token),
    path('generate_api_key/', views.generate_api_key),

    # JSON-based
    path('validate-voucher-json/', views.validate_voucher_json),
    path('redeem-voucher-json/', views.redeem_voucher_json),

    # XML-based (mock TPS)
    path('validate_voucher/', views.validate_voucher_xml),
    path('redeem_voucher/', views.redeem_voucher_xml),

]
