from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsActiveAuthenticated
from tickets.models import TicketType

from .models import ScanHistory, ScanResult
from .serializers import (
    ScanHistorySerializer,
    ScanRequestSerializer,
    TicketScanSerializer,
)
from .services import scan_ticket_code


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


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


def parse_int_filter(value, field_name):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError({field_name: 'Valeur invalide.'})


def parse_date_filter(value, field_name):
    parsed = parse_date(value)
    if parsed is None:
        raise ValidationError({field_name: 'Date invalide.'})
    return parsed


class ScanTicketView(GenericAPIView):
    permission_classes = [IsActiveAuthenticated]
    serializer_class = ScanRequestSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Code QR manquant.', serializer.errors)

        result = scan_ticket_code(serializer.validated_data['code_qr'], request.user)
        ticket = result['ticket']
        return success_response(
            result['message'],
            {
                'result': result['result'],
                'ticket': TicketScanSerializer(ticket).data if ticket else None,
                'history_id': result['history'].id,
            },
        )


class ScanHistoryListView(GenericAPIView):
    permission_classes = [IsActiveAuthenticated]
    serializer_class = ScanHistorySerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        user = self.request.user
        params = self.request.query_params
        queryset = ScanHistory.objects.select_related('ticket', 'scanner').all()

        if user.role == user.Role.SCANNER:
            queryset = queryset.filter(scanner=user)

        result = params.get('result')
        if result:
            if result not in ScanResult.values:
                raise ValidationError({'result': 'Resultat de scan invalide.'})
            queryset = queryset.filter(result=result)

        ticket_type = params.get('ticket_type')
        if ticket_type:
            if ticket_type not in TicketType.values:
                raise ValidationError({'ticket_type': 'Type de ticket invalide.'})
            queryset = queryset.filter(ticket__ticket_type=ticket_type)

        scanner = params.get('scanner')
        if scanner:
            scanner_id = parse_int_filter(scanner, 'scanner')
            if user.role == user.Role.SCANNER and scanner_id != user.id:
                raise PermissionError('Scanner non autorise.')
            queryset = queryset.filter(scanner_id=scanner_id)

        date_from = params.get('date_from')
        if date_from:
            queryset = queryset.filter(created_at__date__gte=parse_date_filter(date_from, 'date_from'))

        date_to = params.get('date_to')
        if date_to:
            queryset = queryset.filter(created_at__date__lte=parse_date_filter(date_to, 'date_to'))

        return queryset

    def get(self, request):
        try:
            queryset = self.get_queryset()
        except PermissionError:
            return error_response(
                'Permission refusee.',
                {'scanner': ['Un scanner ne peut pas filtrer sur un autre scanner.']},
                status.HTTP_403_FORBIDDEN,
            )
        except ValidationError as exc:
            return error_response('Valeur de filtre invalide.', exc.detail)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = self.get_serializer(page, many=True)
        return success_response(
            'Historique recupere.',
            {
                'count': paginator.page.paginator.count,
                'results': serializer.data,
            },
        )


class ScanHistoryDetailView(APIView):
    permission_classes = [IsActiveAuthenticated]

    def get(self, request, pk):
        queryset = ScanHistory.objects.select_related('ticket', 'scanner')
        if request.user.role == request.user.Role.SCANNER:
            queryset = queryset.filter(scanner=request.user)

        history = queryset.filter(pk=pk).first()
        if history is None:
            return error_response('Historique introuvable.', {'detail': 'Historique introuvable.'}, status.HTTP_404_NOT_FOUND)

        return success_response('Scan recupere.', ScanHistorySerializer(history).data)
