from django.urls import path

from .views import (
    TicketBulkDeleteView,
    TicketDetailView,
    TicketImportDetailView,
    TicketImportListCreateView,
    TicketImportTicketsView,
    TicketListCreateView,
)

app_name = 'tickets'

urlpatterns = [
    path('tickets/', TicketListCreateView.as_view(), name='ticket-list-create'),
    path('tickets/bulk-delete/', TicketBulkDeleteView.as_view(), name='ticket-bulk-delete'),
    path('tickets/<int:pk>/', TicketDetailView.as_view(), name='ticket-detail'),
    path('ticket-imports/', TicketImportListCreateView.as_view(), name='ticket-import-list-create'),
    path('ticket-imports/<int:pk>/', TicketImportDetailView.as_view(), name='ticket-import-detail'),
    path('ticket-imports/<int:pk>/tickets/', TicketImportTicketsView.as_view(), name='ticket-import-tickets'),
]
