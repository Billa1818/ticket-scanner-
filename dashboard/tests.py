from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.test import APITestCase

from scans.models import ScanHistory, ScanResult
from tickets.models import Ticket, TicketStatus, TicketType

User = get_user_model()


class DashboardApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='StrongPass123!',
        )
        self.scanner = User.objects.create_user(
            email='scanner@example.com',
            password='StrongPass123!',
        )
        self.inactive_scanner = User.objects.create_user(
            email='inactive@example.com',
            password='StrongPass123!',
            is_active=False,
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

    def seed_dashboard_data(self):
        standard = self.create_ticket()
        vip = self.create_ticket(
            numero_ticket='VIP-001',
            code_qr='VIP-001|secret',
            ticket_type=TicketType.VIP,
            status=TicketStatus.UTILISE,
            scanned_by=self.scanner,
        )
        self.create_ticket(
            numero_ticket='VIP10-001',
            code_qr='VIP10-001|secret',
            ticket_type=TicketType.VIP_10,
            status=TicketStatus.NON_UTILISE,
        )
        ScanHistory.objects.create(
            ticket=vip,
            scanned_code=vip.code_qr,
            result=ScanResult.VALIDE,
            message='Ticket valide.',
            scanner=self.scanner,
        )
        ScanHistory.objects.create(
            ticket=standard,
            scanned_code=standard.code_qr,
            result=ScanResult.DEJA_UTILISE,
            message='Ticket deja utilise.',
            scanner=self.scanner,
        )
        ScanHistory.objects.create(
            ticket=None,
            scanned_code='UNKNOWN',
            result=ScanResult.INVALIDE,
            message='Ticket invalide ou inexistant.',
            scanner=self.admin,
        )

    def test_admin_can_get_global_stats(self):
        self.seed_dashboard_data()
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/stats/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['tickets_total'], 3)
        self.assertEqual(response.data['data']['tickets_standard'], 1)
        self.assertEqual(response.data['data']['tickets_vip'], 1)
        self.assertEqual(response.data['data']['tickets_vip_10'], 1)
        self.assertEqual(response.data['data']['tickets_used'], 1)
        self.assertEqual(response.data['data']['tickets_unused'], 2)
        self.assertEqual(response.data['data']['scans_total'], 3)
        self.assertEqual(response.data['data']['active_scanners'], 1)

    def test_scanner_cannot_get_global_stats(self):
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/dashboard/stats/')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_user_cannot_get_global_stats(self):
        response = self.client.get('/api/v1/dashboard/stats/')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data['success'])

    def test_scanner_can_get_own_stats(self):
        self.seed_dashboard_data()
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/dashboard/scanner-stats/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['scanner_id'], self.scanner.id)
        self.assertEqual(response.data['data']['scans_total'], 2)
        self.assertEqual(response.data['data']['scans_valid'], 1)
        self.assertEqual(response.data['data']['scans_already_used'], 1)
        self.assertEqual(response.data['data']['scans_invalid'], 0)

    def test_admin_gets_own_scanner_stats(self):
        self.seed_dashboard_data()
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/scanner-stats/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['scanner_id'], self.admin.id)
        self.assertEqual(response.data['data']['scans_total'], 1)
        self.assertEqual(response.data['data']['scans_invalid'], 1)

    def test_scanner_stats_filters_by_date_range(self):
        self.seed_dashboard_data()
        old_scan = ScanHistory.objects.filter(scanner=self.scanner, result=ScanResult.DEJA_UTILISE).get()
        ScanHistory.objects.filter(pk=old_scan.pk).update(created_at=timezone.now() - timedelta(days=10))
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/dashboard/scanner-stats/?date_from=%s' % timezone.now().date())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['scans_total'], 1)
        self.assertEqual(response.data['data']['scans_valid'], 1)
        self.assertEqual(response.data['data']['scans_already_used'], 0)

    def test_scanner_stats_rejects_invalid_date(self):
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/dashboard/scanner-stats/?date_from=bad-date')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_scanner_stats_rejects_invalid_date_to(self):
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/dashboard/scanner-stats/?date_to=bad-date')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('date_to', response.data['errors'])

    def test_admin_can_get_recent_scans(self):
        self.seed_dashboard_data()
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/recent-scans/?limit=2')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['data']), 2)
        self.assertIn('scanner', response.data['data'][0])
        self.assertIn('numero_ticket', response.data['data'][0])

    def test_recent_scans_default_limit_is_ten(self):
        self.seed_dashboard_data()
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/recent-scans/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['data']), 3)

    def test_recent_scans_rejects_invalid_limit(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/recent-scans/?limit=0')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])

    def test_recent_scans_rejects_non_integer_limit(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/recent-scans/?limit=abc')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('limit', response.data['errors'])

    def test_recent_scans_rejects_limit_over_maximum(self):
        self.authenticate_as_admin()

        response = self.client.get('/api/v1/dashboard/recent-scans/?limit=101')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('limit', response.data['errors'])

    def test_scanner_cannot_get_recent_scans(self):
        self.authenticate_as_scanner()

        response = self.client.get('/api/v1/dashboard/recent-scans/')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
