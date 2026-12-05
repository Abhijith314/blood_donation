from datetime import timedelta
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase
from core.models import District, Hospital
from .models import User


class AccountTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.district = District.objects.first()
        self.payload = {
            'phone': '+919876543210', 'name': 'Test Donor', 'date_of_birth': '2000-05-14',
            'blood_group': 'O-', 'district': self.district.pk,
        }

    def register(self, **changes):
        return self.client.post('/api/v1/auth/register', self.payload | changes, format='json')

    def login(self, **changes):
        return self.client.post('/api/v1/auth/login', {
            'phone': self.payload['phone'], 'date_of_birth': self.payload['date_of_birth'],
        } | changes, format='json')

    def test_register_login_refresh_and_profile(self):
        self.assertEqual(self.register().status_code, 201)
        user = User.objects.get(phone=self.payload['phone'])
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.whatsapp_opt_in)
        login = self.login()
        self.assertEqual(login.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        profile = self.client.get('/api/v1/me')
        self.assertEqual(profile.data['id'], user.pk)
        update = self.client.patch('/api/v1/me', {'name': 'Updated', 'whatsapp_opt_in': True}, format='json')
        self.assertEqual(update.status_code, 200)
        self.assertTrue(update.data['whatsapp_opt_in'])
        refresh = self.client.post('/api/v1/auth/refresh', {'refresh': login.data['refresh']})
        self.assertEqual(refresh.status_code, 200)

    def test_no_privilege_escalation(self):
        response = self.register(role='ADMIN', is_staff=True, is_superuser=True)
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(phone=self.payload['phone'])
        self.assertEqual(user.role, 'DONOR')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.client.force_authenticate(user)
        self.client.patch('/api/v1/me', {'role': 'ADMIN', 'phone': '+919876543211'}, format='json')
        user.refresh_from_db()
        self.assertEqual(user.role, 'DONOR')
        self.assertEqual(user.phone, self.payload['phone'])

    def test_duplicate_phone(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register().status_code, 400)

    def test_invalid_registration(self):
        for changes in [
            {'phone': '9876543210'}, {'blood_group': 'Unknown'},
            {'prior_blood_count': -1}, {'district': 99999},
            {'date_of_birth': str(timezone.localdate())},
            {'last_donated_on': str(timezone.localdate() + timedelta(days=1))},
        ]:
            with self.subTest(changes=changes):
                cache.clear()
                self.assertEqual(self.register(**changes).status_code, 400)
        self.assertEqual(User.objects.count(), 0)

    def test_private_profile_requires_authentication(self):
        self.assertEqual(self.client.get('/api/v1/me').status_code, 401)

    def test_profile_is_always_current_user(self):
        self.register()
        other = User.objects.create_user(**(self.payload | {'phone': '+919876543211', 'district': self.district}))
        self.client.force_authenticate(other)
        response = self.client.get('/api/v1/me?id=1')
        self.assertEqual(response.data['id'], other.pk)

    def test_wrong_dob_inactive_and_staff_denied(self):
        self.register()
        self.assertEqual(self.login(date_of_birth='2000-05-15').status_code, 400)
        user = User.objects.get(phone=self.payload['phone'])
        user.is_active = False
        user.save()
        self.assertEqual(self.login().status_code, 400)
        user.is_active, user.is_staff = True, True
        user.save()
        self.assertEqual(self.login().status_code, 400)

    def test_login_throttle(self):
        for _ in range(5):
            self.assertEqual(self.login().status_code, 400)
        self.assertEqual(self.login().status_code, 429)

    def test_registration_throttle(self):
        for _ in range(5):
            self.client.post('/api/v1/auth/register', {}, format='json')
        self.assertEqual(self.register().status_code, 429)

    def test_seeded_districts_and_verified_hospitals(self):
        self.assertEqual(len(self.client.get('/api/v1/districts').data), 14)
        Hospital.objects.create(name='Unverified', district=self.district)
        hospital = Hospital.objects.create(name='Verified', district=self.district, is_verified=True)
        response = self.client.get(f'/api/v1/hospitals?district={self.district.pk}')
        self.assertEqual([row['id'] for row in response.data], [hospital.pk])
        self.assertEqual(self.client.get('/api/v1/hospitals?district=invalid').status_code, 400)
