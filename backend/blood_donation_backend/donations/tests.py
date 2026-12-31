from datetime import date, timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from accounts.models import User
from core.models import District
from .models import Donation


class DonationTests(APITestCase):
    def setUp(self):
        fields = dict(name='Donor', date_of_birth=date(1990, 1, 1), blood_group='O+', district=District.objects.first())
        self.user = User.objects.create_user(phone='+919876543210', prior_blood_count=2, **fields)
        self.other = User.objects.create_user(phone='+919876543211', **fields)
        self.client.force_authenticate(self.user)
        self.payload = dict(donation_date='2020-01-01', donation_type='BLOOD', hospital_name_text='Donation centre', weight_kg='65.50')

    def add(self, **changes):
        return self.client.post('/api/v1/donations', self.payload | changes, format='json')

    def test_create_persists_measurements_and_summary(self):
        response = self.add(bp_systolic=120, bp_diastolic=80)
        self.assertEqual(response.status_code, 201, response.data)
        self.user.refresh_from_db()
        self.assertEqual(self.user.last_donated_on, date(2020, 1, 1))
        summary = self.client.get('/api/v1/me/dashboard').data
        self.assertEqual(summary['totals']['BLOOD'], 3)
        self.assertEqual(summary['monthly'], [{'month': '2020-01', 'BLOOD': 1, 'SDP': 0, 'WBC': 0}])
        self.assertEqual(self.client.get('/api/v1/donations').data['count'], 1)
        health = self.client.get('/api/v1/me/health-stats').data
        self.assertEqual(float(health[0]['weight_kg']), 65.5)
        self.assertIsNone(health[0]['hemoglobin'])

    def test_prior_transfer_keeps_lifetime_total_and_exhaustion_is_atomic(self):
        self.assertEqual(self.add(counted_in_prior=True).status_code, 201)
        self.user.refresh_from_db()
        self.assertEqual(self.user.prior_blood_count, 1)
        self.assertEqual(self.client.get('/api/v1/me/dashboard').data['totals']['BLOOD'], 2)
        self.assertEqual(self.add(counted_in_prior=True, donation_date='2021-01-01').status_code, 201)
        self.assertEqual(self.add(counted_in_prior=True).status_code, 400)
        self.assertEqual(Donation.objects.count(), 2)
        self.user.refresh_from_db()
        self.assertEqual(self.client.get('/api/v1/me/dashboard').data['totals']['BLOOD'], 2)

    def test_prior_cannot_cover_post_join_donation_or_wrong_type(self):
        self.user.date_joined = timezone.now() - timedelta(days=10)
        self.user.save()
        self.assertEqual(self.add(counted_in_prior=True, donation_date=str(timezone.localdate())).status_code, 400)
        self.assertEqual(self.add(counted_in_prior=True, donation_type='SDP').status_code, 400)

    def test_backfill_never_moves_last_date_backwards(self):
        self.add(donation_date='2022-01-01')
        self.add(donation_date='2020-01-01')
        self.user.refresh_from_db()
        self.assertEqual(self.user.last_donated_on, date(2022, 1, 1))

    def test_validation(self):
        for changes in [
            {'donation_date': str(timezone.localdate() + timedelta(days=1))},
            {'donation_date': '1980-01-01'}, {'donation_type': 'PLASMA'},
            {'bp_systolic': 120}, {'bp_diastolic': 80},
            {'bp_systolic': 80, 'bp_diastolic': 90},
            {'bp_systolic': 230, 'bp_diastolic': 80},
            {'weight_kg': -1}, {'hemoglobin': 40}, {'pulse': 0}, {'hospital': 999999},
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.add(**changes).status_code, 400)
        self.assertFalse(Donation.objects.exists())

    def test_ownership_cannot_be_forged_and_other_records_are_private(self):
        response = self.add(donor=self.other.pk, source='ADMIN')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Donation.objects.get().donor_id, self.user.pk)
        self.assertEqual(Donation.objects.get().source, 'SELF')
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f'/api/v1/donations?donor={self.user.pk}').data['count'], 0)
        self.assertEqual(self.client.get('/api/v1/me/health-stats').data, [])
        self.assertEqual(self.client.get('/api/v1/me/dashboard').data['totals']['BLOOD'], 0)

    def test_anonymous_access_denied(self):
        self.client.force_authenticate(None)
        for endpoint in ['/donations', '/me/dashboard', '/me/health-stats']:
            self.assertEqual(self.client.get('/api/v1' + endpoint).status_code, 401)
        self.assertEqual(self.add().status_code, 401)

    def test_history_paginates_and_health_is_chronological(self):
        Donation.objects.bulk_create([Donation(donor=self.user, donation_date=date(2020, 1, day), donation_type='BLOOD') for day in range(1, 26)])
        first = self.client.get('/api/v1/donations').data
        self.assertEqual(first['count'], 25)
        self.assertEqual(len(first['results']), 20)
        self.assertEqual(len(self.client.get('/api/v1/donations?page=2').data['results']), 5)
        series = self.client.get('/api/v1/me/health-stats').data
        self.assertEqual([row['donation_date'] for row in series], sorted(row['donation_date'] for row in series))
