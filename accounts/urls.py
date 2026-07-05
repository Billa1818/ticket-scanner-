from django.urls import path

from .views import (
    LoginView,
    LogoutView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RefreshView,
    ScannerActivateView,
    ScannerDeactivateView,
    ScannerDetailView,
    ScannerListCreateView,
    ScannerSendPasswordResetView,
    PasswordChangeView,
)

app_name = 'accounts'

urlpatterns = [
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('auth/token/refresh/', RefreshView.as_view(), name='token-refresh'),
    path('auth/me/', MeView.as_view(), name='me'),
    path('auth/password/change/', PasswordChangeView.as_view(), name='password-change'),
    path('auth/password-reset/request/', PasswordResetRequestView.as_view(), name='password-reset-request'),
    path('auth/password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('scanners/', ScannerListCreateView.as_view(), name='scanner-list-create'),
    path('scanners/<int:pk>/', ScannerDetailView.as_view(), name='scanner-detail'),
    path('scanners/<int:pk>/activate/', ScannerActivateView.as_view(), name='scanner-activate'),
    path('scanners/<int:pk>/deactivate/', ScannerDeactivateView.as_view(), name='scanner-deactivate'),
    path('scanners/<int:pk>/send-password-reset/', ScannerSendPasswordResetView.as_view(), name='scanner-send-password-reset'),
]
