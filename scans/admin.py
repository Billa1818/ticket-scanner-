from django.contrib import admin

from .models import ScanHistory


@admin.register(ScanHistory)
class ScanHistoryAdmin(admin.ModelAdmin):
    list_display = ('result', 'ticket', 'scanner', 'created_at')
    list_filter = ('result', 'created_at')
    search_fields = ('scanned_code', 'ticket__numero_ticket', 'scanner__email')
    readonly_fields = ('created_at',)
