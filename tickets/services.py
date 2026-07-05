import csv
from io import StringIO

from django.db import transaction

from .models import Ticket, TicketImport, TicketStatus

REQUIRED_CSV_COLUMNS = {'numero_ticket', 'code_qr', 'statut'}


class CSVImportError(Exception):
    def __init__(self, message, errors=None, status_code=400):
        self.message = message
        self.errors = errors or {}
        self.status_code = status_code
        super().__init__(message)


def import_tickets_from_csv(uploaded_file, ticket_type, imported_by):
    file_name = uploaded_file.name
    if not file_name.lower().endswith('.csv'):
        raise CSVImportError('Fichier non CSV.', {'file': ['Le fichier doit etre un CSV.']})

    try:
        content = uploaded_file.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise CSVImportError('Fichier CSV illisible.', {'file': ['Encodage CSV invalide.']})

    if not content.strip():
        raise CSVImportError('Fichier vide ou aucune ligne valide.', {'file': ['Fichier vide.']}, 422)

    reader = csv.DictReader(StringIO(content))
    fieldnames = set(reader.fieldnames or [])
    missing_columns = sorted(REQUIRED_CSV_COLUMNS - fieldnames)
    if missing_columns:
        raise CSVImportError(
            'Colonnes obligatoires manquantes.',
            {'columns': missing_columns},
        )

    parsed_rows = []
    row_errors = []
    seen_numero_tickets = set()
    seen_code_qrs = set()
    total_rows = 0

    for line_number, row in enumerate(reader, start=2):
        total_rows += 1
        numero_ticket = (row.get('numero_ticket') or '').strip()
        code_qr = (row.get('code_qr') or '').strip()
        status = (row.get('statut') or '').strip()
        errors = []

        if not numero_ticket:
            errors.append('Numero de ticket manquant.')
        elif numero_ticket in seen_numero_tickets:
            errors.append('Numero de ticket en doublon dans le fichier.')
        else:
            seen_numero_tickets.add(numero_ticket)

        if not code_qr:
            errors.append('Code QR manquant.')
        elif code_qr in seen_code_qrs:
            errors.append('Code QR en doublon dans le fichier.')
        else:
            seen_code_qrs.add(code_qr)

        if status not in TicketStatus.values:
            errors.append('Statut invalide.')

        parsed_rows.append(
            {
                'line': line_number,
                'numero_ticket': numero_ticket,
                'code_qr': code_qr,
                'status': status,
                'errors': errors,
            }
        )

    if total_rows == 0:
        raise CSVImportError('Fichier vide ou aucune ligne valide.', {'file': ['Aucune ligne trouvee.']}, 422)

    numero_tickets = [row['numero_ticket'] for row in parsed_rows if row['numero_ticket']]
    code_qrs = [row['code_qr'] for row in parsed_rows if row['code_qr']]
    existing_numero_tickets = set(
        Ticket.objects.filter(
            numero_ticket__in=numero_tickets,
            ticket_type=ticket_type
        ).values_list('numero_ticket', flat=True)
    )
    existing_code_qrs = set(Ticket.objects.filter(code_qr__in=code_qrs).values_list('code_qr', flat=True))

    valid_rows = []
    for row in parsed_rows:
        errors = list(row['errors'])
        if row['numero_ticket'] in existing_numero_tickets:
            errors.append('Numero de ticket deja utilise.')
        if row['code_qr'] in existing_code_qrs:
            errors.append('Code QR deja utilise.')

        if errors:
            row_errors.append({'line': row['line'], 'message': ' '.join(errors)})
            continue

        valid_rows.append(row)

    if not valid_rows:
        raise CSVImportError(
            'Fichier vide ou aucune ligne valide.',
            {'rows': row_errors},
            422,
        )

    with transaction.atomic():
        ticket_import = TicketImport.objects.create(
            file_name=file_name,
            ticket_type=ticket_type,
            imported_by=imported_by,
            total_rows=total_rows,
            valid_rows=len(valid_rows),
            rejected_rows=len(row_errors),
        )
        tickets = [
            Ticket(
                numero_ticket=row['numero_ticket'],
                code_qr=row['code_qr'],
                ticket_type=ticket_type,
                status=row['status'],
                import_batch=ticket_import,
                created_by=imported_by,
            )
            for row in valid_rows
        ]
        Ticket.objects.bulk_create(tickets)

    return {
        'import': ticket_import,
        'errors': row_errors,
    }
