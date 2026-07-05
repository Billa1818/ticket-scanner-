from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AccountsApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='StrongPass123!',
            first_name='Admin',
            last_name='Principal',
        )
        self.scanner = User.objects.create_user(
            email='scanner@example.com',
            password='StrongPass123!',
            first_name='Jean',
            last_name='Dupont',
        )

    def login(self, email, password):
        return self.client.post(
            '/api/v1/auth/login/',
            {'email': email, 'password': password},
            format='json',
        )

    def test_admin_can_login_and_get_profile(self):
        response = self.login('admin@example.com', 'StrongPass123!')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('access', response.data['data'])
        self.assertEqual(response.data['data']['user']['role'], User.Role.ADMIN)

        token = response.data['data']['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        profile_response = self.client.get('/api/v1/auth/me/')

        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data['data']['email'], 'admin@example.com')

    def test_login_missing_credentials_returns_400(self):
        response = self.client.post('/api/v1/auth/login/', {'email': 'admin@example.com'}, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('password', response.data['errors'])

    def test_refresh_token_returns_new_access_token(self):
        login_response = self.login('admin@example.com', 'StrongPass123!')
        refresh = login_response.data['data']['refresh']

        response = self.client.post('/api/v1/auth/token/refresh/', {'refresh': refresh}, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('access', response.data['data'])
        self.assertIn('refresh', response.data['data'])

    def test_admin_can_create_scanner_and_email_is_sent(self):
        login_response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['data']['access']}")

        response = self.client.post(
            '/api/v1/scanners/',
            {
                'email': 'new-scanner@example.com',
                'first_name': 'Nouveau',
                'last_name': 'Scanner',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='new-scanner@example.com', role=User.Role.SCANNER).exists())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('new-scanner@example.com', mail.outbox[0].to)
        self.assertIn('http://localhost:5173/password-reset/confirm/', mail.outbox[0].body)

    def test_admin_cannot_create_scanner_without_first_or_last_name(self):
        login_response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['data']['access']}")

        response = self.client.post(
            '/api/v1/scanners/',
            {
                'email': 'missing-name@example.com',
                'first_name': 'Nouveau',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('last_name', response.data['errors'])

    def test_scanner_cannot_create_scanner(self):
        login_response = self.login('scanner@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['data']['access']}")

        response = self.client.post(
            '/api/v1/scanners/',
            {
                'email': 'blocked@example.com',
                'first_name': 'Blocked',
                'last_name': 'User',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_inactive_scanner_cannot_login(self):
        self.scanner.is_active = False
        self.scanner.save(update_fields=['is_active'])

        response = self.login('scanner@example.com', 'StrongPass123!')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(response.data['success'])

    def test_admin_can_deactivate_and_activate_scanner(self):
        login_response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['data']['access']}")

        deactivate_response = self.client.post(f'/api/v1/scanners/{self.scanner.id}/deactivate/')
        self.scanner.refresh_from_db()

        self.assertEqual(deactivate_response.status_code, status.HTTP_200_OK)
        self.assertFalse(self.scanner.is_active)

        activate_response = self.client.post(f'/api/v1/scanners/{self.scanner.id}/activate/')
        self.scanner.refresh_from_db()

        self.assertEqual(activate_response.status_code, status.HTTP_200_OK)
        self.assertTrue(self.scanner.is_active)

    def test_password_reset_confirm_sets_new_password(self):
        login_response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['data']['access']}")
        create_response = self.client.post(
            '/api/v1/scanners/',
            {
                'email': 'reset-scanner@example.com',
                'first_name': 'Reset',
                'last_name': 'Scanner',
            },
            format='json',
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)

        body = mail.outbox[-1].body
        query = body.split('uid=')[1]
        uid, token_part = query.split('&token=')
        token = token_part.split()[0].strip()

        response = self.client.post(
            '/api/v1/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': token,
                'password': 'NewStrongPass123!',
                'password_confirm': 'NewStrongPass123!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.login('reset-scanner@example.com', 'NewStrongPass123!').status_code, status.HTTP_200_OK)

    def test_password_reset_confirm_invalid_token_returns_401(self):
        uid = urlsafe_base64_encode(force_bytes(self.scanner.pk))

        response = self.client.post(
            '/api/v1/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': 'invalid-token',
                'password': 'NewStrongPass123!',
                'password_confirm': 'NewStrongPass123!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data['success'])

    def test_password_reset_confirm_unknown_user_returns_404(self):
        uid = urlsafe_base64_encode(force_bytes(999999))

        response = self.client.post(
            '/api/v1/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': 'invalid-token',
                'password': 'NewStrongPass123!',
                'password_confirm': 'NewStrongPass123!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(response.data['success'])

    def test_send_password_reset_for_non_scanner_returns_422(self):
        login_response = self.login('admin@example.com', 'StrongPass123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_response.data['data']['access']}")

        response = self.client.post(f'/api/v1/scanners/{self.admin.id}/send-password-reset/')

        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertFalse(response.data['success'])
