from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


TYPES = [('BLOOD', 'Whole blood'), ('SDP', 'SDP'), ('WBC', 'WBC')]


class Donation(models.Model):
    donor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='donations')
    donation_date = models.DateField()
    donation_type = models.CharField(max_length=5, choices=TYPES)
    hospital = models.ForeignKey('core.Hospital', null=True, blank=True, on_delete=models.PROTECT)
    hospital_name_text = models.CharField(max_length=200, blank=True)
    bp_systolic = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(70), MaxValueValidator(220)])
    bp_diastolic = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(40), MaxValueValidator(140)])
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(500)])
    hemoglobin = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(30)])
    pulse = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(20), MaxValueValidator(250)])
    source = models.CharField(max_length=10, default='SELF', editable=False)
    counted_in_prior = models.BooleanField(default=False, editable=False)
    notes = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-donation_date', '-id']
        indexes = [models.Index(fields=['donor', '-donation_date'])]
        constraints = [models.CheckConstraint(condition=models.Q(donation_type__in=['BLOOD', 'SDP', 'WBC']), name='valid_donation_type')]
