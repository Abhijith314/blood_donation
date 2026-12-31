"""Exercise the request API on the selected database; all test rows are rolled back."""
from uuid import uuid4
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import override_settings
from rest_framework.test import APIClient
from accounts.models import User
from core.models import District, Hospital
from requirements.models import Requirement


class Command(BaseCommand):
    help = 'Verify request creation, privacy, approval and rejection in a rolled-back transaction. Use a development branch.'

    def handle(self, *args, **options):
        def check(condition, message):
            if not condition:
                raise CommandError(message)

        with override_settings(ALLOWED_HOSTS=['testserver'], SECURE_SSL_REDIRECT=False), transaction.atomic():
            marker = uuid4().hex[:10]
            district = District.objects.first()
            check(district is not None, 'Seed districts before running this check.')
            users = []
            for index in range(3):
                phone = '+99' + str(int(uuid4().hex[:11], 16)).zfill(14)[-12:]
                user = User.objects.create_user(phone=phone, name=f'Workflow check {marker}', date_of_birth='2000-01-01',
                                                blood_group='O+', district=district, is_staff=index == 2, is_superuser=index == 2)
                users.append(user)
            donor, other, admin = users
            hospital = Hospital.objects.create(name=f'Workflow check {marker}', district=district, is_verified=True)
            client = APIClient()
            client.force_authenticate(donor)
            payload = dict(patient_name='Synthetic test patient', patient_id=marker, case_details='Temporary verification only',
                           blood_group='O+', hospital=hospital.pk, bystander_name='Synthetic contact', contact_number='+919000000000',
                           needs=[dict(donation_type='BLOOD', units_needed=2), dict(donation_type='SDP', units_needed=1)])
            created = client.post('/api/v1/requirements', payload, format='json')
            check(created.status_code == 201, 'Request creation failed.')
            pk = created.data['id']
            check(created.data['status'] == 'PENDING', 'Creation bypassed pending review.')
            check(client.post(f'/api/v1/requirements/{pk}/approve', {}, format='json').status_code == 403, 'Donor review was not denied.')
            client.force_authenticate(other)
            check(client.get(f'/api/v1/requirements/{pk}').status_code == 404, 'Pending request leaked.')
            client.force_authenticate(admin)
            approved = client.post(f'/api/v1/requirements/{pk}/approve', dict(bystander_verified=True, hospital_verified=True), format='json')
            check(approved.status_code == 200, 'Approval failed.')
            obj = Requirement.objects.get(pk=pk)
            check(obj.reviews.count() == 1 and obj.approved_by_id == admin.pk, 'Review audit was not recorded.')
            check(client.post(f'/api/v1/requirements/{pk}/approve', {}, format='json').status_code == 400, 'Duplicate approval was not blocked.')
            client.force_authenticate(other)
            summary = client.get(f'/api/v1/requirements/{pk}')
            check(summary.status_code == 200 and 'contact_number' not in summary.data and 'patient_id' not in summary.data, 'Approved summary exposed sensitive data.')
            client.force_authenticate(donor)
            second = client.post('/api/v1/requirements', payload, format='json')
            check(second.status_code == 201, 'Second request creation failed.')
            client.force_authenticate(admin)
            rejected = client.post(f"/api/v1/requirements/{second.data['id']}/reject", {'rejection_reason': 'Unable to verify test case'}, format='json')
            check(rejected.status_code == 200, 'Rejection failed.')
            client.force_authenticate(donor)
            own = client.get('/api/v1/me/requirements')
            check(own.status_code == 200 and own.data['count'] == 2, 'Own request history failed.')
            transaction.set_rollback(True)
        self.stdout.write(self.style.SUCCESS('Request workflow passed; synthetic rows rolled back.'))
