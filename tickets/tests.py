from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Ticket, TicketImport, TicketStatus, TicketType

User = get_user_model()


class TicketsApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='StrongPass123!',
        )
        self.scanner = User.objects.create_user(
            email='scanner@example.com',
            password='StrongPass123!',
        )

    def login(self, email, password):
        return self.client.post(
            '/api/v1/auth/login/',
            {'email': email, 'password': password},
            format='json',
        )

    def authenticate_as_admin(self):
        response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")

    def authenticate_as_scanner(self):
        response = self.login('scanner@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")

    def test_admin_can_create_ticket_manually(self):
        self.authenticate_as_admin()

        response = self.client.post(
            '/api/v1/tickets/',
            {
                'numero_ticket': 'TICKET-000001',
                'code_qr': 'TICKET-000001|secret',
                'ticket_type': TicketType.STANDARD,
                'status': TicketStatus.NON_UTILISE,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['success'])
        ticket = Ticket.objects.get(numero_ticket='TICKET-000001')
        self.assertEqual(ticket.created_by, self.admin)

    def test_admin_cannot_create_ticket_with_missing_required_fields(self):
        self.authenticate_as_admin()

        response = self.client.post(
            '/api/v1/tickets/',
            {
                'numero_ticket': 'TICKET-000001',
                'ticket_type': TicketType.STANDARD,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('code_qr', response.data['errors'])

    def test_scanner_cannot_access_ticket_list(self):
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/tickets/')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(response.data['success'])

    def test_duplicate_numero_ticket_returns_conflict(self):
        self.authenticate_as_admin()
        Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )

        response = self.client.post(
            '/api/v1/tickets/',
            {
                'numero_ticket': 'TICKET-000001',
                'code_qr': 'TICKET-000002|secret',
                'ticket_type': TicketType.STANDARD,
                'status': TicketStatus.NON_UTILISE,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('numero_ticket', response.data['errors'])

    def test_duplicate_code_qr_returns_conflict(self):
        self.authenticate_as_admin()
        Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='DUPLICATE-CODE',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )

        response = self.client.post(
            '/api/v1/tickets/',
            {
                'numero_ticket': 'TICKET-000002',
                'code_qr': 'DUPLICATE-CODE',
                'ticket_type': TicketType.VIP,
                'status': TicketStatus.NON_UTILISE,
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('code_qr', response.data['errors'])

    def test_admin_can_filter_ticket_list(self):
        self.authenticate_as_admin()
        Ticket.objects.create(
            numero_ticket='STD-001',
            code_qr='STD-001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )
        Ticket.objects.create(
            numero_ticket='VIP-001',
            code_qr='VIP-001|secret',
            ticket_type=TicketType.VIP,
            status=TicketStatus.UTILISE,
            scanned_by=self.scanner,
            scanned_at=timezone.now(),
            created_by=self.admin,
        )

        response = self.client.get('/api/v1/tickets/?ticket_type=vip&status=utilise&scanner=%s' % self.scanner.id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['count'], 1)
        self.assertEqual(response.data['data']['results'][0]['numero_ticket'], 'VIP-001')

    def test_ticket_list_returns_all_matching_tickets_without_pagination(self):
        self.authenticate_as_admin()
        for index in range(25):
            Ticket.objects.create(
                numero_ticket=f'TICKET-{index:06d}',
                code_qr=f'TICKET-{index:06d}|secret',
                ticket_type=TicketType.STANDARD,
                status=TicketStatus.NON_UTILISE,
                created_by=self.admin,
            )

        response = self.client.get('/api/v1/tickets/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['count'], 25)
        self.assertEqual(len(response.data['data']['results']), 25)

    def test_invalid_ticket_filter_returns_bad_request(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/tickets/?ticket_type=invalid')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('ticket_type', response.data['errors'])

    def test_admin_can_update_ticket(self):
        self.authenticate_as_admin()
        ticket = Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )

        response = self.client.patch(
            f'/api/v1/tickets/{ticket.id}/',
            {'ticket_type': TicketType.VIP_10, 'status': TicketStatus.UTILISE},
            format='json',
        )
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(ticket.ticket_type, TicketType.VIP_10)
        self.assertEqual(ticket.status, TicketStatus.UTILISE)

    def test_update_ticket_duplicate_code_qr_returns_conflict(self):
        self.authenticate_as_admin()
        first = Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )
        second = Ticket.objects.create(
            numero_ticket='TICKET-000002',
            code_qr='TICKET-000002|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )

        response = self.client.patch(
            f'/api/v1/tickets/{second.id}/',
            {'code_qr': first.code_qr},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn('code_qr', response.data['errors'])

    def test_admin_can_delete_ticket(self):
        self.authenticate_as_admin()
        ticket = Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )

        response = self.client.delete(f'/api/v1/tickets/{ticket.id}/')

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Ticket.objects.filter(id=ticket.id).exists())

    def test_admin_can_bulk_delete_tickets(self):
        self.authenticate_as_admin()
        first = Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )
        second = Ticket.objects.create(
            numero_ticket='TICKET-000002',
            code_qr='TICKET-000002|secret',
            ticket_type=TicketType.VIP,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )

        response = self.client.post(
            '/api/v1/tickets/bulk-delete/',
            {'ids': [first.id, second.id]},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['deleted_count'], 2)
        self.assertEqual(Ticket.objects.count(), 0)

    def test_bulk_delete_without_existing_tickets_returns_not_found(self):
        self.authenticate_as_admin()

        response = self.client.post('/api/v1/tickets/bulk-delete/', {'ids': [999999]}, format='json')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(response.data['success'])


class TicketImportsApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='StrongPass123!',
        )
        self.scanner = User.objects.create_user(
            email='scanner@example.com',
            password='StrongPass123!',
        )

    def login(self, email, password):
        return self.client.post(
            '/api/v1/auth/login/',
            {'email': email, 'password': password},
            format='json',
        )

    def authenticate_as_admin(self):
        response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")

    def authenticate_as_scanner(self):
        response = self.login('scanner@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")

    def csv_file(self, content, name='tickets.csv'):
        return SimpleUploadedFile(name, content.encode('utf-8'), content_type='text/csv')

    def test_admin_can_import_valid_csv(self):
        self.authenticate_as_admin()
        csv_content = (
            'numero_ticket,code_qr,statut\n'
            'TICKET-000001,TICKET-000001|secret,non_utilise\n'
            'TICKET-000002,TICKET-000002|secret,utilise\n'
        )

        response = self.client.post(
            '/api/v1/ticket-imports/',
            {'file': self.csv_file(csv_content), 'ticket_type': TicketType.VIP},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TicketImport.objects.count(), 1)
        self.assertEqual(Ticket.objects.count(), 2)
        ticket_import = TicketImport.objects.get()
        self.assertEqual(ticket_import.total_rows, 2)
        self.assertEqual(ticket_import.valid_rows, 2)
        self.assertEqual(ticket_import.rejected_rows, 0)
        self.assertEqual(Ticket.objects.get(numero_ticket='TICKET-000001').ticket_type, TicketType.VIP)

    def test_import_csv_with_line_errors_creates_valid_tickets(self):
        self.authenticate_as_admin()
        Ticket.objects.create(
            numero_ticket='EXISTING',
            code_qr='EXISTING|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            created_by=self.admin,
        )
        csv_content = (
            'numero_ticket,code_qr,statut\n'
            'VALID-001,VALID-001|secret,non_utilise\n'
            ',MISSING-NUMBER|secret,non_utilise\n'
            'BAD-STATUS,BAD-STATUS|secret,bloque\n'
            'EXISTING,NEW-CODE|secret,non_utilise\n'
            'DUP-001,DUP-001|secret,non_utilise\n'
            'DUP-001,DUP-002|secret,non_utilise\n'
        )

        response = self.client.post(
            '/api/v1/ticket-imports/',
            {'file': self.csv_file(csv_content), 'ticket_type': TicketType.STANDARD},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['data']['valid_rows'], 2)
        self.assertEqual(response.data['data']['rejected_rows'], 4)
        self.assertEqual(len(response.data['data']['errors']), 4)
        self.assertTrue(Ticket.objects.filter(numero_ticket='VALID-001').exists())
        self.assertTrue(Ticket.objects.filter(numero_ticket='DUP-001').exists())

    def test_import_csv_missing_columns_returns_bad_request(self):
        self.authenticate_as_admin()
        csv_content = 'numero_ticket,statut\nTICKET-000001,non_utilise\n'

        response = self.client.post(
            '/api/v1/ticket-imports/',
            {'file': self.csv_file(csv_content), 'ticket_type': TicketType.STANDARD},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TicketImport.objects.count(), 0)
        self.assertIn('columns', response.data['errors'])

    def test_import_non_csv_file_returns_bad_request(self):
        self.authenticate_as_admin()
        csv_content = 'numero_ticket,code_qr,statut\nTICKET-000001,TICKET-000001|secret,non_utilise\n'

        response = self.client.post(
            '/api/v1/ticket-imports/',
            {'file': self.csv_file(csv_content, name='tickets.txt'), 'ticket_type': TicketType.STANDARD},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('file', response.data['errors'])

    def test_import_csv_without_valid_rows_returns_unprocessable_entity(self):
        self.authenticate_as_admin()
        csv_content = (
            'numero_ticket,code_qr,statut\n'
            ',,non_utilise\n'
            'INVALID-001,INVALID-001|secret,invalide\n'
        )

        response = self.client.post(
            '/api/v1/ticket-imports/',
            {'file': self.csv_file(csv_content), 'ticket_type': TicketType.STANDARD},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertEqual(TicketImport.objects.count(), 0)
        self.assertEqual(Ticket.objects.count(), 0)

    def test_scanner_cannot_import_csv(self):
        self.authenticate_as_scanner()
        csv_content = 'numero_ticket,code_qr,statut\nTICKET-000001,TICKET-000001|secret,non_utilise\n'

        response = self.client.post(
            '/api/v1/ticket-imports/',
            {'file': self.csv_file(csv_content), 'ticket_type': TicketType.STANDARD},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_list_imports_and_import_tickets(self):
        self.authenticate_as_admin()
        ticket_import = TicketImport.objects.create(
            file_name='tickets.csv',
            ticket_type=TicketType.STANDARD,
            imported_by=self.admin,
            total_rows=1,
            valid_rows=1,
            rejected_rows=0,
        )
        Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            import_batch=ticket_import,
            created_by=self.admin,
        )

        imports_response = self.client.get('/api/v1/ticket-imports/?ticket_type=standard')
        tickets_response = self.client.get(f'/api/v1/ticket-imports/{ticket_import.id}/tickets/')

        self.assertEqual(imports_response.status_code, status.HTTP_200_OK)
        self.assertEqual(imports_response.data['data']['count'], 1)
        self.assertEqual(tickets_response.status_code, status.HTTP_200_OK)
        self.assertEqual(tickets_response.data['data']['count'], 1)

    def test_invalid_import_filter_returns_bad_request(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/ticket-imports/?ticket_type=invalid')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('ticket_type', response.data['errors'])

    def test_invalid_import_tickets_filter_returns_bad_request(self):
        self.authenticate_as_admin()
        ticket_import = TicketImport.objects.create(
            file_name='tickets.csv',
            ticket_type=TicketType.STANDARD,
            imported_by=self.admin,
            total_rows=1,
            valid_rows=1,
            rejected_rows=0,
        )

        response = self.client.get(f'/api/v1/ticket-imports/{ticket_import.id}/tickets/?status=invalid')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('status', response.data['errors'])

    def test_admin_can_delete_import_with_related_tickets(self):
        self.authenticate_as_admin()
        ticket_import = TicketImport.objects.create(
            file_name='tickets.csv',
            ticket_type=TicketType.STANDARD,
            imported_by=self.admin,
            total_rows=2,
            valid_rows=2,
            rejected_rows=0,
        )
        Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            import_batch=ticket_import,
            created_by=self.admin,
        )

        response = self.client.delete(f'/api/v1/ticket-imports/{ticket_import.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['deleted_tickets'], 1)
        self.assertFalse(TicketImport.objects.filter(id=ticket_import.id).exists())
        self.assertEqual(Ticket.objects.count(), 0)

    def test_admin_can_delete_import_tickets_without_deleting_import(self):
        self.authenticate_as_admin()
        ticket_import = TicketImport.objects.create(
            file_name='tickets.csv',
            ticket_type=TicketType.STANDARD,
            imported_by=self.admin,
            total_rows=2,
            valid_rows=2,
            rejected_rows=0,
        )
        Ticket.objects.create(
            numero_ticket='TICKET-000001',
            code_qr='TICKET-000001|secret',
            ticket_type=TicketType.STANDARD,
            status=TicketStatus.NON_UTILISE,
            import_batch=ticket_import,
            created_by=self.admin,
        )

        response = self.client.delete(f'/api/v1/ticket-imports/{ticket_import.id}/tickets/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['deleted_tickets'], 1)
        self.assertTrue(TicketImport.objects.filter(id=ticket_import.id).exists())
        self.assertEqual(Ticket.objects.count(), 0)

    def test_delete_import_tickets_without_related_tickets_returns_conflict(self):
        self.authenticate_as_admin()
        ticket_import = TicketImport.objects.create(
            file_name='tickets.csv',
            ticket_type=TicketType.STANDARD,
            imported_by=self.admin,
            total_rows=0,
            valid_rows=0,
            rejected_rows=0,
        )

        response = self.client.delete(f'/api/v1/ticket-imports/{ticket_import.id}/tickets/')

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(response.data['success'])
