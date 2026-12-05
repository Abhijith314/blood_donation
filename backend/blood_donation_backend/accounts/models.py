from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from core.models import phone_validator

BLOOD_GROUPS = [(group, group) for group in ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')]


class UserManager(BaseUserManager):
    def create_user(self, phone, password=None, **extra_fields):
        user = self.model(phone=phone, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        if not password:
            raise ValueError('An administrator must have a password.')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'ADMIN')
        if not extra_fields['is_staff'] or not extra_fields['is_superuser']:
            raise ValueError('Superusers must have staff and superuser privileges.')
        return self.create_user(phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    phone = models.CharField(max_length=16, unique=True, validators=[phone_validator])
    name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    district = models.ForeignKey('core.District', on_delete=models.PROTECT)
    address = models.TextField(blank=True)
    prior_blood_count = models.PositiveIntegerField(default=0)
    prior_sdp_count = models.PositiveIntegerField(default=0)
    prior_wbc_count = models.PositiveIntegerField(default=0)
    last_donated_on = models.DateField(null=True, blank=True)
    is_willing = models.BooleanField(default=True)
    whatsapp_opt_in = models.BooleanField(default=False)
    role = models.CharField(max_length=10, choices=[('DONOR', 'Donor'), ('ADMIN', 'Admin')], default='DONOR')
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)
    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = ['name', 'date_of_birth', 'blood_group', 'district']
    objects = UserManager()

    class Meta:
        indexes = [models.Index(fields=['blood_group', 'district'])]
        constraints = [models.CheckConstraint(condition=models.Q(blood_group__in=[g[0] for g in BLOOD_GROUPS]), name='valid_blood_group')]

    def __str__(self):
        return self.name
