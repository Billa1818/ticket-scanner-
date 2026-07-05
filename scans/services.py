from django.db import transaction
from django.utils import timezone

from tickets.models import Ticket, TicketStatus

from .models import ScanHistory, ScanResult


@transaction.atomic
def scan_ticket_code(code_qr, scanner):
    ticket = Ticket.objects.select_for_update().filter(code_qr=code_qr).first()

    if ticket is None:
        history = ScanHistory.objects.create(
            ticket=None,
            scanned_code=code_qr,
            result=ScanResult.INVALIDE,
            message='Ticket invalide ou inexistant.',
            scanner=scanner,
        )
        return {
            'result': ScanResult.INVALIDE,
            'message': history.message,
            'ticket': None,
            'history': history,
        }

    if ticket.status == TicketStatus.NON_UTILISE:
        ticket.status = TicketStatus.UTILISE
        ticket.scanned_at = timezone.now()
        ticket.scanned_by = scanner
        ticket.save(update_fields=['status', 'scanned_at', 'scanned_by', 'updated_at'])
        history = ScanHistory.objects.create(
            ticket=ticket,
            scanned_code=code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=scanner,
        )
        return {
            'result': ScanResult.VALIDE,
            'message': history.message,
            'ticket': ticket,
            'history': history,
        }

    history = ScanHistory.objects.create(
        ticket=ticket,
        scanned_code=code_qr,
        result=ScanResult.DEJA_UTILISE,
        message='Ticket deja utilise.',
        scanner=scanner,
    )
    return {
        'result': ScanResult.DEJA_UTILISE,
        'message': history.message,
        'ticket': ticket,
        'history': history,
    }
