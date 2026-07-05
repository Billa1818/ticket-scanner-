from django.urls import path

from .views import ScanHistoryDetailView, ScanHistoryListView, ScanTicketView

app_name = 'scans'

urlpatterns = [
    path('scans/scan/', ScanTicketView.as_view(), name='scan-ticket'),
    path('scans/history/', ScanHistoryListView.as_view(), name='scan-history-list'),
    path('scans/history/<int:pk>/', ScanHistoryDetailView.as_view(), name='scan-history-detail'),
]
