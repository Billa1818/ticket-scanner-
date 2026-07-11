from django.db.models import Q
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole

from .models import Ticket, TicketImport, TicketStatus, TicketType
from .serializers import (
    TicketBulkDeleteSerializer,
    TicketImportSerializer,
    TicketImportUploadSerializer,
    TicketSerializer,
)
from .services import CSVImportError, import_tickets_from_csv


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


def duplicate_errors(data, instance=None):
    errors = {}
    numero_ticket = data.get('numero_ticket')
    code_qr = data.get('code_qr')
    ticket_type = data.get('ticket_type')

    if instance and not ticket_type:
        ticket_type = instance.ticket_type

    if numero_ticket and ticket_type:
        queryset = Ticket.objects.filter(numero_ticket=numero_ticket, ticket_type=ticket_type)
        if instance is not None:
            queryset = queryset.exclude(pk=instance.pk)
        if queryset.exists():
            errors['numero_ticket'] = ['Numero de ticket deja utilise pour ce type.']

    if code_qr:
        queryset = Ticket.objects.filter(code_qr=code_qr)
        if instance is not None:
            queryset = queryset.exclude(pk=instance.pk)
        if queryset.exists():
            errors['code_qr'] = ['Code QR deja utilise.']

    return errors


class TicketListCreateView(GenericAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TicketSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        queryset = Ticket.objects.select_related('import_batch', 'scanned_by', 'created_by').all()
        params = self.request.query_params

        ticket_type = params.get('ticket_type')
        if ticket_type:
            if ticket_type not in TicketType.values:
                raise ValidationError({'ticket_type': 'Type de ticket invalide.'})
            queryset = queryset.filter(ticket_type=ticket_type)

        ticket_status = params.get('status')
        if ticket_status:
            if ticket_status not in TicketStatus.values:
                raise ValidationError({'status': 'Statut invalide.'})
            queryset = queryset.filter(status=ticket_status)

        scanner = params.get('scanner')
        if scanner:
            queryset = queryset.filter(scanned_by_id=parse_int_filter(scanner, 'scanner'))

        import_batch = params.get('import_batch')
        if import_batch:
            queryset = queryset.filter(import_batch_id=parse_int_filter(import_batch, 'import_batch'))

        numero_ticket = params.get('numero_ticket')
        if numero_ticket:
            queryset = queryset.filter(numero_ticket__icontains=numero_ticket)

        search = params.get('search')
        if search:
            queryset = queryset.filter(Q(numero_ticket__icontains=search) | Q(code_qr__icontains=search))

        scanned_at_from = params.get('scanned_at_from')
        if scanned_at_from:
            queryset = queryset.filter(scanned_at__date__gte=parse_date_filter(scanned_at_from, 'scanned_at_from'))

        scanned_at_to = params.get('scanned_at_to')
        if scanned_at_to:
            queryset = queryset.filter(scanned_at__date__lte=parse_date_filter(scanned_at_to, 'scanned_at_to'))

        return queryset

    def get(self, request):
        try:
            queryset = self.get_queryset()
        except ValidationError as exc:
            return error_response('Valeur de filtre invalide.', exc.detail)

        serializer = self.get_serializer(queryset, many=True)
        return success_response(
            'Tickets recuperes.',
            {
                'count': queryset.count(),
                'results': serializer.data,
            },
        )

    def post(self, request):
        errors = duplicate_errors(request.data)
        if errors:
            return error_response('Doublon detecte.', errors, status.HTTP_409_CONFLICT)

        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Champs obligatoires manquants ou invalides.', serializer.errors)

        ticket = serializer.save(created_by=request.user)
        return success_response('Ticket cree.', self.get_serializer(ticket).data, status.HTTP_201_CREATED)


class TicketDetailView(GenericAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TicketSerializer

    def get_object(self, pk):
        return Ticket.objects.select_related('import_batch', 'scanned_by', 'created_by').filter(pk=pk).first()

    def get(self, request, pk):
        ticket = self.get_object(pk)
        if ticket is None:
            return error_response('Ticket introuvable.', {'detail': 'Ticket introuvable.'}, status.HTTP_404_NOT_FOUND)
        return success_response('Ticket recupere.', self.get_serializer(ticket).data)

    def patch(self, request, pk):
        ticket = self.get_object(pk)
        if ticket is None:
            return error_response('Ticket introuvable.', {'detail': 'Ticket introuvable.'}, status.HTTP_404_NOT_FOUND)

        errors = duplicate_errors(request.data, ticket)
        if errors:
            return error_response('Doublon detecte.', errors, status.HTTP_409_CONFLICT)

        serializer = self.get_serializer(ticket, data=request.data, partial=True)
        if not serializer.is_valid():
            return error_response('Donnees invalides.', serializer.errors)

        ticket = serializer.save()
        return success_response('Ticket modifie.', self.get_serializer(ticket).data)

    def delete(self, request, pk):
        ticket = self.get_object(pk)
        if ticket is None:
            return error_response('Ticket introuvable.', {'detail': 'Ticket introuvable.'}, status.HTTP_404_NOT_FOUND)
        ticket.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TicketBulkDeleteView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = TicketBulkDeleteSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Liste ids manquante ou vide.', serializer.errors)

        ids = serializer.validated_data['ids']
        queryset = Ticket.objects.filter(id__in=ids)
        existing_count = queryset.count()
        if existing_count == 0:
            return error_response('Aucun ticket trouve.', {'ids': ['Aucun ticket trouve.']}, status.HTTP_404_NOT_FOUND)

        queryset.delete()
        return success_response('Tickets supprimes.', {'deleted_count': existing_count})


class TicketImportListCreateView(GenericAPIView):
    permission_classes = [IsAdminRole]
    pagination_class = StandardPagination
    parser_classes = [MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return TicketImportUploadSerializer
        return TicketImportSerializer

    def get_queryset(self):
        queryset = TicketImport.objects.select_related('imported_by').all()
        params = self.request.query_params

        ticket_type = params.get('ticket_type')
        if ticket_type:
            if ticket_type not in TicketType.values:
                raise ValidationError({'ticket_type': 'Type de ticket invalide.'})
            queryset = queryset.filter(ticket_type=ticket_type)

        created_at_from = params.get('created_at_from')
        if created_at_from:
            queryset = queryset.filter(created_at__date__gte=parse_date_filter(created_at_from, 'created_at_from'))

        created_at_to = params.get('created_at_to')
        if created_at_to:
            queryset = queryset.filter(created_at__date__lte=parse_date_filter(created_at_to, 'created_at_to'))

        return queryset

    def get(self, request):
        try:
            queryset = self.get_queryset()
        except ValidationError as exc:
            return error_response('Filtre invalide.', exc.detail)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = TicketImportSerializer(page, many=True)
        return success_response(
            'Imports recuperes.',
            {
                'count': paginator.page.paginator.count,
                'results': serializer.data,
            },
        )

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Fichier ou type de ticket invalide.', serializer.errors)

        try:
            result = import_tickets_from_csv(
                uploaded_file=serializer.validated_data['file'],
                ticket_type=serializer.validated_data['ticket_type'],
                imported_by=request.user,
            )
        except CSVImportError as exc:
            return error_response(exc.message, exc.errors, exc.status_code)

        ticket_import = result['import']
        data = TicketImportSerializer(ticket_import).data
        data['errors'] = result['errors']
        return success_response('Import CSV termine.', data, status.HTTP_201_CREATED)


class TicketImportDetailView(GenericAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TicketImportSerializer

    def get_object(self, pk):
        return TicketImport.objects.select_related('imported_by').filter(pk=pk).first()

    def get(self, request, pk):
        ticket_import = self.get_object(pk)
        if ticket_import is None:
            return error_response('Import introuvable.', {'detail': 'Import introuvable.'}, status.HTTP_404_NOT_FOUND)
        return success_response('Import recupere.', self.get_serializer(ticket_import).data)

    def delete(self, request, pk):
        ticket_import = self.get_object(pk)
        if ticket_import is None:
            return error_response('Import introuvable.', {'detail': 'Import introuvable.'}, status.HTTP_404_NOT_FOUND)

        deleted_tickets = ticket_import.tickets.count()
        import_id = ticket_import.id
        ticket_import.delete()
        return success_response(
            'Import et tickets lies supprimes.',
            {'import_id': import_id, 'deleted_tickets': deleted_tickets},
        )


class TicketImportTicketsView(GenericAPIView):
    permission_classes = [IsAdminRole]
    serializer_class = TicketSerializer
    pagination_class = StandardPagination

    def get_import(self):
        return TicketImport.objects.filter(pk=self.kwargs['pk']).first()

    def get_queryset(self, ticket_import):
        queryset = ticket_import.tickets.select_related('import_batch', 'scanned_by', 'created_by').all()
        ticket_status = self.request.query_params.get('status')
        if ticket_status:
            if ticket_status not in TicketStatus.values:
                raise ValidationError({'status': 'Statut invalide.'})
            queryset = queryset.filter(status=ticket_status)
        return queryset

    def get(self, request, pk):
        ticket_import = self.get_import()
        if ticket_import is None:
            return error_response('Import introuvable.', {'detail': 'Import introuvable.'}, status.HTTP_404_NOT_FOUND)

        try:
            queryset = self.get_queryset(ticket_import)
        except ValidationError as exc:
            return error_response('Filtre invalide.', exc.detail)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = self.get_serializer(page, many=True)
        return success_response(
            "Tickets de l'import recuperes.",
            {
                'import_id': ticket_import.id,
                'count': paginator.page.paginator.count,
                'results': serializer.data,
            },
        )

    def delete(self, request, pk):
        ticket_import = self.get_import()
        if ticket_import is None:
            return error_response('Import introuvable.', {'detail': 'Import introuvable.'}, status.HTTP_404_NOT_FOUND)

        queryset = ticket_import.tickets.all()
        deleted_tickets = queryset.count()
        if deleted_tickets == 0:
            return error_response(
                'Aucun ticket lie a cet import.',
                {'detail': 'Aucun ticket lie a cet import.'},
                status.HTTP_409_CONFLICT,
            )

        queryset.delete()
        return success_response(
            "Tickets de l'import supprimes.",
            {'import_id': ticket_import.id, 'deleted_tickets': deleted_tickets},
        )
