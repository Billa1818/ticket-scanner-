from django.contrib.auth import get_user_model
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsActiveAuthenticated, IsAdminRole
from scans.models import ScanHistory, ScanResult
from tickets.models import Ticket, TicketStatus, TicketType

User = get_user_model()


def success_response(message, data=None, status_code=status.HTTP_200_OK):
    return Response(
        {
            'success': True,
            'message': message,
            'data': data,
        },
        status=status_code,
    )


def error_response(message, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    return Response(
        {
            'success': False,
            'message': message,
            'errors': errors or {},
        },
        status=status_code,
    )


def parse_date_filter(value, field_name):
    parsed = parse_date(value)
    if parsed is None:
        raise ValueError(field_name)
    return parsed


class DashboardStatsView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        data = {
            'tickets_total': Ticket.objects.count(),
            'tickets_standard': Ticket.objects.filter(ticket_type=TicketType.STANDARD).count(),
            'tickets_vip': Ticket.objects.filter(ticket_type=TicketType.VIP).count(),
            'tickets_vip_10': Ticket.objects.filter(ticket_type=TicketType.VIP_10).count(),
            'tickets_used': Ticket.objects.filter(status=TicketStatus.UTILISE).count(),
            'tickets_unused': Ticket.objects.filter(status=TicketStatus.NON_UTILISE).count(),
            'scans_total': ScanHistory.objects.count(),
            'active_scanners': User.objects.filter(role=User.Role.SCANNER, is_active=True).count(),
        }
        return success_response('Statistiques recuperees.', data)


class ScannerStatsView(APIView):
    permission_classes = [IsActiveAuthenticated]

    def get(self, request):
        queryset = ScanHistory.objects.filter(scanner=request.user)
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        try:
            if date_from:
                queryset = queryset.filter(created_at__date__gte=parse_date_filter(date_from, 'date_from'))
            if date_to:
                queryset = queryset.filter(created_at__date__lte=parse_date_filter(date_to, 'date_to'))
        except ValueError as exc:
            return error_response('Date invalide.', {str(exc): ['Date invalide.']})

        data = {
            'scanner_id': request.user.id,
            'scans_total': queryset.count(),
            'scans_valid': queryset.filter(result=ScanResult.VALIDE).count(),
            'scans_already_used': queryset.filter(result=ScanResult.DEJA_UTILISE).count(),
            'scans_invalid': queryset.filter(result=ScanResult.INVALIDE).count(),
        }
        return success_response('Statistiques scanner recuperees.', data)


class RecentScansView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        raw_limit = request.query_params.get('limit', '10')
        try:
            limit = int(raw_limit)
        except (TypeError, ValueError):
            return error_response('Limit invalide.', {'limit': ['Limit invalide.']})

        if limit < 1 or limit > 100:
            return error_response('Limit invalide.', {'limit': ['Limit doit etre entre 1 et 100.']})

        scans = ScanHistory.objects.select_related('ticket', 'scanner').order_by('-created_at')[:limit]
        data = [
            {
                'id': scan.id,
                'result': scan.result,
                'message': scan.message,
                'scanner': scan.scanner.email,
                'numero_ticket': scan.ticket.numero_ticket if scan.ticket else None,
                'created_at': scan.created_at,
            }
            for scan in scans
        ]
        return success_response('Derniers scans recuperes.', data)
