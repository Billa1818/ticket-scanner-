from django.contrib import admin

from .models import Ticket, TicketImport


@admin.register(TicketImport)
class TicketImportAdmin(admin.ModelAdmin):
    list_display = ('file_name', 'ticket_type', 'imported_by', 'total_rows', 'valid_rows', 'rejected_rows', 'created_at')
    list_filter = ('ticket_type', 'created_at')
    search_fields = ('file_name', 'imported_by__email')
    readonly_fields = ('created_at',)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('numero_ticket', 'ticket_type', 'status', 'import_batch', 'scanned_by', 'scanned_at', 'created_at')
    list_filter = ('ticket_type', 'status', 'created_at', 'scanned_at')
    search_fields = ('numero_ticket', 'code_qr', 'scanned_by__email', 'created_by__email')
    readonly_fields = ('created_at', 'updated_at')
