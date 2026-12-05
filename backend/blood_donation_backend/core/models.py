from django.db import models
from django.core.validators import RegexValidator

phone_validator = RegexValidator(r'^\+[1-9]\d{7,14}$', 'Use international format, for example +919876543210.')


class District(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Hospital(models.Model):
    name = models.CharField(max_length=200)
    district = models.ForeignKey(District, on_delete=models.PROTECT)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=16, blank=True, validators=[phone_validator])
    is_verified = models.BooleanField(default=False)

    class Meta:
        ordering = ['name', 'id']

    def __str__(self):
        return self.name
