from django.urls import path

from .views import DashboardStatsView, RecentScansView, ScannerStatsView

app_name = 'dashboard'

urlpatterns = [
    path('stats/', DashboardStatsView.as_view(), name='stats'),
    path('scanner-stats/', ScannerStatsView.as_view(), name='scanner-stats'),
    path('recent-scans/', RecentScansView.as_view(), name='recent-scans'),
]
