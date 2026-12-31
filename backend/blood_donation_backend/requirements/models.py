from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from accounts.models import BLOOD_GROUPS
from core.models import phone_validator
from donations.models import TYPES


class Requirement(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        FULFILLED = 'FULFILLED', 'Fulfilled'
        CANCELLED = 'CANCELLED', 'Cancelled'
        EXPIRED = 'EXPIRED', 'Expired'

    patient_name = models.CharField(max_length=100)
    patient_id = models.CharField(max_length=50)
    case_details = models.TextField(max_length=4000)
    patient_age = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(120)])
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    hospital = models.ForeignKey('core.Hospital', on_delete=models.PROTECT)
    bystander_name = models.CharField(max_length=100)
    contact_number = models.CharField(max_length=16, validators=[phone_validator])
    needed_by = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='blood_requests')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='approved_requests')
    approved_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='reviewed_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['status', 'blood_group'])]
        constraints = [
            models.CheckConstraint(condition=models.Q(blood_group__in=[g[0] for g in BLOOD_GROUPS]), name='requirement_valid_group'),
            models.CheckConstraint(condition=models.Q(status__in=['PENDING', 'APPROVED', 'REJECTED', 'FULFILLED', 'CANCELLED', 'EXPIRED']), name='requirement_valid_status'),
        ]

    def __str__(self):
        return f'Request #{self.pk} — {self.blood_group} — {self.get_status_display()}'


class RequirementNeed(models.Model):
    requirement = models.ForeignKey(Requirement, on_delete=models.CASCADE, related_name='needs')
    donation_type = models.CharField(max_length=5, choices=TYPES)
    units_needed = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1000)])
    units_fulfilled = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['requirement', 'donation_type'], name='unique_requirement_type'),
            models.CheckConstraint(condition=models.Q(donation_type__in=['BLOOD', 'SDP', 'WBC']), name='need_valid_type'),
            models.CheckConstraint(condition=models.Q(units_needed__gte=1, units_needed__lte=1000), name='need_valid_units'),
            models.CheckConstraint(condition=models.Q(units_fulfilled__lte=models.F('units_needed')), name='need_not_overfulfilled'),
        ]


class RequirementReview(models.Model):
    requirement = models.ForeignKey(Requirement, on_delete=models.PROTECT, related_name='reviews')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=12, choices=[('APPROVED', 'Approved'), ('REJECTED', 'Rejected')])
    bystander_verified = models.BooleanField(default=False)
    hospital_verified = models.BooleanField(default=False)
    notes = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
