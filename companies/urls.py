from django.urls import path
from . import views

urlpatterns = [
    path('auth/register/', views.register),
    path('auth/login/', views.login_view),
    path('auth/logout/', views.logout_view),
    path('auth/forgot-password/', views.forgot_password),
    path('auth/check-reset-token/', views.check_reset_token),
    path('auth/reset-password/', views.reset_password),
    path('auth/change-password/', views.change_password),
    path('company/settings/', views.company_settings),
    path('company/revoke-api-key/', views.revoke_api_key),
    path('superadmin/companies/', views.admin_companies),
    path('superadmin/toggle-approval/', views.toggle_approval),
]