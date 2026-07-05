from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from tickets.models import Ticket, TicketStatus, TicketType

from .models import ScanHistory, ScanResult

User = get_user_model()


class ScansApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='StrongPass123!',
        )
        self.scanner = User.objects.create_user(
            email='scanner@example.com',
            password='StrongPass123!',
        )
        self.other_scanner = User.objects.create_user(
            email='other-scanner@example.com',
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

    def authenticate_as_other_scanner(self):
        response = self.login('other-scanner@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['data']['access']}")

    def create_ticket(self, **kwargs):
        defaults = {
            'numero_ticket': 'TICKET-000001',
            'code_qr': 'TICKET-000001|secret',
            'ticket_type': TicketType.STANDARD,
            'status': TicketStatus.NON_UTILISE,
            'created_by': self.admin,
        }
        defaults.update(kwargs)
        return Ticket.objects.create(**defaults)

    def test_valid_scan_marks_ticket_used_and_creates_history(self):
        ticket = self.create_ticket()
        self.authenticate_as_scanner()

        response = self.client.post('/api/v1/scans/scan/', {'code_qr': ticket.code_qr}, format='json')
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['result'], ScanResult.VALIDE)
        self.assertEqual(ticket.status, TicketStatus.UTILISE)
        self.assertEqual(ticket.scanned_by, self.scanner)
        self.assertIsNotNone(ticket.scanned_at)
        self.assertEqual(ScanHistory.objects.count(), 1)
        self.assertEqual(ScanHistory.objects.get().result, ScanResult.VALIDE)

    def test_admin_can_scan_ticket(self):
        ticket = self.create_ticket()
        self.authenticate_as_admin()

        response = self.client.post('/api/v1/scans/scan/', {'code_qr': ticket.code_qr}, format='json')
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['result'], ScanResult.VALIDE)
        self.assertEqual(ticket.scanned_by, self.admin)

    def test_already_used_scan_creates_history_without_modifying_ticket(self):
        first_scan_time = timezone.now()
        ticket = self.create_ticket(
            status=TicketStatus.UTILISE,
            scanned_by=self.other_scanner,
            scanned_at=first_scan_time,
        )
        self.authenticate_as_scanner()

        response = self.client.post('/api/v1/scans/scan/', {'code_qr': ticket.code_qr}, format='json')
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['result'], ScanResult.DEJA_UTILISE)
        self.assertEqual(ticket.scanned_by, self.other_scanner)
        self.assertEqual(ticket.scanned_at, first_scan_time)
        self.assertEqual(ScanHistory.objects.count(), 1)
        self.assertEqual(ScanHistory.objects.get().scanner, self.scanner)

    def test_invalid_scan_creates_history_without_ticket(self):
        self.authenticate_as_scanner()

        response = self.client.post('/api/v1/scans/scan/', {'code_qr': 'UNKNOWN-CODE'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['result'], ScanResult.INVALIDE)
        self.assertIsNone(response.data['data']['ticket'])
        history = ScanHistory.objects.get()
        self.assertIsNone(history.ticket)
        self.assertEqual(history.scanned_code, 'UNKNOWN-CODE')

    def test_scan_requires_code_qr(self):
        self.authenticate_as_scanner()

        response = self.client.post('/api/v1/scans/scan/', {}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_inactive_scanner_cannot_scan(self):
        self.scanner.is_active = False
        self.scanner.save(update_fields=['is_active'])

        login_response = self.login('scanner@example.com', 'StrongPass123!')

        self.assertEqual(login_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_scanner_deactivated_after_login_cannot_scan_with_existing_token(self):
        ticket = self.create_ticket()
        login_response = self.login('scanner@example.com', 'StrongPass123!')
        token = login_response.data['data']['access']
        self.scanner.is_active = False
        self.scanner.save(update_fields=['is_active'])
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        response = self.client.post('/api/v1/scans/scan/', {'code_qr': ticket.code_qr}, format='json')
        ticket.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(ticket.status, TicketStatus.NON_UTILISE)
        self.assertEqual(ScanHistory.objects.count(), 0)

    def test_admin_can_see_all_history(self):
        ticket = self.create_ticket()
        ScanHistory.objects.create(
            ticket=ticket,
            scanned_code=ticket.code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=self.scanner,
        )
        ScanHistory.objects.create(
            ticket=None,
            scanned_code='UNKNOWN',
            result=ScanResult.INVALIDE,
            message='Ticket invalide ou inexistant.',
            scanner=self.other_scanner,
        )
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/scans/history/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['count'], 2)

    def test_scanner_sees_only_own_history(self):
        ticket = self.create_ticket()
        own_history = ScanHistory.objects.create(
            ticket=ticket,
            scanned_code=ticket.code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=self.scanner,
        )
        ScanHistory.objects.create(
            ticket=None,
            scanned_code='UNKNOWN',
            result=ScanResult.INVALIDE,
            message='Ticket invalide ou inexistant.',
            scanner=self.other_scanner,
        )
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/scans/history/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['count'], 1)
        self.assertEqual(response.data['data']['results'][0]['id'], own_history.id)

    def test_scanner_cannot_filter_on_other_scanner(self):
        self.authenticate_as_scanner()

        response = self.client.get(f'/api/v1/scans/history/?scanner={self.other_scanner.id}')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_invalid_history_result_filter_returns_bad_request(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/scans/history/?result=invalid')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('result', response.data['errors'])

    def test_invalid_history_ticket_type_filter_returns_bad_request(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/scans/history/?ticket_type=invalid')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('ticket_type', response.data['errors'])

    def test_invalid_history_scanner_filter_returns_bad_request(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/scans/history/?scanner=abc')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('scanner', response.data['errors'])

    def test_invalid_history_date_filter_returns_bad_request(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/scans/history/?date_from=not-a-date')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('date_from', response.data['errors'])

    def test_admin_can_view_history_detail(self):
        ticket = self.create_ticket()
        history = ScanHistory.objects.create(
            ticket=ticket,
            scanned_code=ticket.code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=self.scanner,
        )
        self.authenticate_as_admin()

        response = self.client.get(f'/api/v1/scans/history/{history.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['id'], history.id)

    def test_scanner_can_view_own_history_detail(self):
        ticket = self.create_ticket()
        history = ScanHistory.objects.create(
            ticket=ticket,
            scanned_code=ticket.code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=self.scanner,
        )
        self.authenticate_as_scanner()

        response = self.client.get(f'/api/v1/scans/history/{history.id}/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['id'], history.id)

    def test_scanner_cannot_view_other_history_detail(self):
        history = ScanHistory.objects.create(
            ticket=None,
            scanned_code='UNKNOWN',
            result=ScanResult.INVALIDE,
            message='Ticket invalide ou inexistant.',
            scanner=self.other_scanner,
        )
        self.authenticate_as_scanner()

        response = self.client.get(f'/api/v1/scans/history/{history.id}/')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_history_filters_by_result_and_ticket_type(self):
        ticket = self.create_ticket(ticket_type=TicketType.VIP)
        ScanHistory.objects.create(
            ticket=ticket,
            scanned_code=ticket.code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=self.scanner,
        )
        ScanHistory.objects.create(
            ticket=None,
            scanned_code='UNKNOWN',
            result=ScanResult.INVALIDE,
            message='Ticket invalide ou inexistant.',
            scanner=self.scanner,
        )
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/scans/history/?result=valide&ticket_type=vip')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['count'], 1)
        self.assertEqual(response.data['data']['results'][0]['result'], ScanResult.VALIDE)
