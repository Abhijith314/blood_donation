from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from accounts.models import User
from core.models import District, Hospital
from .models import Requirement, RequirementNeed, RequirementReview
from .services import review_requirement


class RequestTests(APITestCase):
    def setUp(self):
        district = District.objects.first()
        profile = dict(name='Test donor', date_of_birth='2000-05-14', blood_group='O+', district=district)
        self.donor = User.objects.create_user(phone='+919000000001', **profile)
        self.other = User.objects.create_user(phone='+919000000002', **profile)
        self.admin = User.objects.create_superuser(phone='+919000000003', password='test-password', **profile)
        self.staff = User.objects.create_user(phone='+919000000004', is_staff=True, **profile)
        self.hospital = Hospital.objects.create(name='Test hospital', district=district, is_verified=True)
        self.payload = dict(patient_name='Test patient', patient_id='TEST-1', case_details='Test request',
                            blood_group='O+', hospital=self.hospital.pk, bystander_name='Test contact',
                            contact_number='+919000000005', needed_by=str(timezone.localdate()),
                            needs=[dict(donation_type='BLOOD', units_needed=2), dict(donation_type='SDP', units_needed=1)])
        self.client.force_authenticate(self.donor)

    def create(self, **changes):
        return self.client.post('/api/v1/requirements', self.payload | changes, format='json')

    def pending(self):
        result = self.create()
        self.assertEqual(result.status_code, 201, result.data)
        return Requirement.objects.get(pk=result.data['id'])

    def review(self, obj, action='approve', **data):
        return self.client.post(f'/api/v1/requirements/{obj.pk}/{action}', data, format='json')

    def test_create_mixed_needs_and_private_history(self):
        obj = self.pending()
        self.assertEqual(obj.status, 'PENDING')
        self.assertEqual(obj.created_by, self.donor)
        self.assertEqual(obj.needs.count(), 2)
        self.assertIsNone(obj.approved_by)
        self.assertEqual(self.client.get('/api/v1/me/requirements').data['count'], 1)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get('/api/v1/me/requirements').data['count'], 0)
        self.assertEqual(self.client.get(f'/api/v1/requirements/{obj.pk}').status_code, 404)

    def test_forged_workflow_and_creator_fields_rejected(self):
        for changes in [{'status': 'APPROVED'}, {'created_by': self.admin.pk}, {'approved_by': self.admin.pk},
                        {'rejection_reason': 'forged'}, {'needs': [{'donation_type': 'BLOOD', 'units_needed': 1, 'units_fulfilled': 1}]}]:
            with self.subTest(changes=changes):
                self.assertEqual(self.create(**changes).status_code, 400)
        self.assertEqual(Requirement.objects.count(), 0)

    def test_invalid_input_creates_no_partial_request(self):
        for changes in [{'needs': []}, {'needs': [{'donation_type': 'BLOOD', 'units_needed': 0}]},
                        {'needs': [{'donation_type': 'BLOOD', 'units_needed': 1001}]},
                        {'needs': [{'donation_type': 'BLOOD', 'units_needed': 1}] * 2},
                        {'needs': [{'donation_type': 'INVALID', 'units_needed': 1}]},
                        {'needs': [None]}, {'phone': 'unexpected'}, {'blood_group': 'unknown'},
                        {'contact_number': '123'}, {'patient_age': -1}, {'patient_age': 121},
                        {'needed_by': str(timezone.localdate() - timedelta(days=1))}]:
            with self.subTest(changes=changes):
                self.assertEqual(self.create(**changes).status_code, 400)
        self.assertEqual(Requirement.objects.count(), 0)
        self.assertEqual(RequirementNeed.objects.count(), 0)

    def test_unverified_hospital_blocked_and_anonymous_denied(self):
        self.hospital.is_verified = False
        self.hospital.save()
        self.assertEqual(self.create().status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.create().status_code, 401)
        self.assertEqual(self.client.get('/api/v1/me/requirements').status_code, 401)

    def test_admin_creation_also_starts_pending(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.create().data['status'], 'PENDING')

    def test_request_history_pagination(self):
        for _ in range(21):
            self.pending()
        result = self.client.get('/api/v1/me/requirements')
        self.assertEqual(result.data['count'], 21)
        self.assertEqual(len(result.data['results']), 20)
        self.assertEqual(len(self.client.get('/api/v1/me/requirements?page=2').data['results']), 1)

    def test_donor_and_unprivileged_staff_cannot_review(self):
        obj = self.pending()
        for user in (self.donor, self.other, self.staff):
            self.client.force_authenticate(user)
            self.assertEqual(self.review(obj, bystander_verified=True, hospital_verified=True).status_code, 403)
        obj.refresh_from_db()
        self.assertEqual(obj.status, 'PENDING')

    def test_approval_checks_audit_and_no_repeat(self):
        obj = self.pending()
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.review(obj).status_code, 400)
        result = self.review(obj, bystander_verified=True, hospital_verified=True, notes='Verified with both contacts')
        self.assertEqual(result.status_code, 200)
        obj.refresh_from_db()
        self.assertEqual(obj.status, 'APPROVED')
        self.assertEqual(obj.approved_by, self.admin)
        self.assertEqual(obj.reviewed_by, self.admin)
        self.assertIsNotNone(obj.approved_at)
        self.assertTrue(obj.reviews.get().hospital_verified)
        self.assertEqual(self.review(obj, bystander_verified=True, hospital_verified=True).status_code, 400)
        self.assertEqual(self.review(obj, 'reject', rejection_reason='Cannot overwrite').status_code, 400)
        self.assertEqual(obj.reviews.count(), 1)

    def test_rejection_reason_and_visibility(self):
        obj = self.pending()
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.review(obj, 'reject', rejection_reason='   ').status_code, 400)
        self.assertEqual(self.review(obj, 'reject', rejection_reason='Unable to verify hospital record').status_code, 200)
        obj.refresh_from_db()
        self.assertEqual(obj.status, 'REJECTED')
        self.assertIsNone(obj.approved_by)
        self.assertEqual(obj.reviews.get().notes, obj.rejection_reason)
        self.client.force_authenticate(self.donor)
        self.assertEqual(self.client.get(f'/api/v1/requirements/{obj.pk}').data['rejection_reason'], obj.rejection_reason)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f'/api/v1/requirements/{obj.pk}').status_code, 404)

    def test_approved_summary_masks_sensitive_fields(self):
        obj = self.pending()
        review_requirement(requirement_id=obj.pk, reviewer=self.admin, action='APPROVED', bystander_verified=True, hospital_verified=True)
        self.client.force_authenticate(self.other)
        result = self.client.get(f'/api/v1/requirements/{obj.pk}')
        self.assertEqual(result.status_code, 200)
        for name in ['contact_number', 'patient_id', 'patient_name', 'case_details', 'bystander_name']:
            self.assertNotIn(name, result.data)
        self.client.force_authenticate(self.donor)
        self.assertIn('contact_number', self.client.get(f'/api/v1/requirements/{obj.pk}').data)

    def test_expired_date_and_unverified_hospital_cannot_be_approved(self):
        obj = self.pending()
        Requirement.objects.filter(pk=obj.pk).update(needed_by=timezone.localdate() - timedelta(days=1))
        with self.assertRaises(ValidationError):
            review_requirement(requirement_id=obj.pk, reviewer=self.admin, action='APPROVED', bystander_verified=True, hospital_verified=True)
        Requirement.objects.filter(pk=obj.pk).update(needed_by=None)
        self.hospital.is_verified = False
        self.hospital.save()
        with self.assertRaises(ValidationError):
            review_requirement(requirement_id=obj.pk, reviewer=self.admin, action='APPROVED', bystander_verified=True, hospital_verified=True)

    def test_audit_failure_rolls_back_status(self):
        obj = self.pending()
        with patch('requirements.services.RequirementReview.objects.create', side_effect=RuntimeError('Audit unavailable')):
            with self.assertRaises(RuntimeError):
                review_requirement(requirement_id=obj.pk, reviewer=self.admin, action='APPROVED', bystander_verified=True, hospital_verified=True)
        obj.refresh_from_db()
        self.assertEqual(obj.status, 'PENDING')
        self.assertIsNone(obj.approved_at)

    def test_admin_pages_and_review_form(self):
        obj = self.pending()
        browser = Client()
        path = reverse('admin:requirements_requirement_review', args=[obj.pk])
        self.assertEqual(browser.get(path).status_code, 302)
        browser.force_login(self.donor)
        self.assertEqual(browser.get(path).status_code, 302)
        browser.force_login(self.staff)
        self.assertEqual(browser.get(path).status_code, 403)
        browser.force_login(self.admin)
        self.assertContains(browser.get(reverse('admin:requirements_requirement_changelist')), 'Pending review')
        self.assertContains(browser.get(path), 'I contacted the bystander')
        self.assertEqual(browser.post(path, {'action': 'APPROVED', 'bystander_verified': 'on', 'hospital_verified': 'on'}).status_code, 302)
        self.assertContains(browser.get(path), 'already been reviewed')
        obj.refresh_from_db()
        self.assertEqual(obj.status, 'APPROVED')
        # Default change form cannot bypass the review service.
        browser.post(reverse('admin:requirements_requirement_change', args=[obj.pk]), {'status': 'PENDING'})
        obj.refresh_from_db()
        self.assertEqual(obj.status, 'APPROVED')

    def test_admin_add_uses_shared_creation_validation(self):
        browser = Client()
        browser.force_login(self.admin)
        path = reverse('admin:requirements_requirement_add')
        self.assertEqual(browser.get(path).status_code, 200)
        values = {key: value for key, value in self.payload.items() if key != 'needs'}
        values.update(blood_units=2, sdp_units=1, wbc_units=0)
        self.assertEqual(browser.post(path, values).status_code, 302)
        obj = Requirement.objects.get()
        self.assertEqual(obj.status, 'PENDING')
        self.assertEqual(obj.created_by, self.admin)
        self.assertEqual(obj.needs.count(), 2)
        self.assertContains(browser.post(path, values | {'blood_units': 0, 'sdp_units': 0}), 'This list may not be empty')
        self.assertEqual(Requirement.objects.count(), 1)

    def test_staff_with_review_permission_and_csrf(self):
        obj = self.pending()
        self.staff.user_permissions.add(Permission.objects.get(codename='change_requirement'))
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.review(obj, 'reject', rejection_reason='Not verified').status_code, 200)
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.admin)
        self.assertEqual(browser.post(reverse('admin:requirements_requirement_review', args=[obj.pk]), {'action': 'REJECTED', 'notes': 'No CSRF'}).status_code, 403)
