from django.utils import timezone
from rest_framework import serializers
from .models import User
from core.models import phone_validator


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'phone', 'name', 'date_of_birth', 'blood_group', 'district', 'address',
                  'prior_blood_count', 'prior_sdp_count', 'prior_wbc_count', 'last_donated_on',
                  'is_willing', 'whatsapp_opt_in', 'role']
        read_only_fields = ['id', 'phone', 'date_of_birth', 'blood_group', 'role',
                            'prior_blood_count', 'prior_sdp_count', 'prior_wbc_count', 'last_donated_on']


class RegisterSerializer(ProfileSerializer):
    class Meta(ProfileSerializer.Meta):
        read_only_fields = ['id', 'role']

    def validate_date_of_birth(self, value):
        today = timezone.localdate()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        if not 18 <= age <= 65:
            raise serializers.ValidationError('Registration requires an age between 18 and 65.')
        return value

    def validate(self, attrs):
        last = attrs.get('last_donated_on')
        if last and (last > timezone.localdate() or last < attrs['date_of_birth']):
            raise serializers.ValidationError({'last_donated_on': 'Use a date after birth and no later than today.'})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField(validators=[phone_validator])
    date_of_birth = serializers.DateField()

    def validate(self, attrs):
        # DOB login is donor-only. Staff must use password authentication in Django admin.
        user = User.objects.filter(**attrs, is_active=True, is_staff=False, is_superuser=False, role='DONOR').first()
        if user is None:
            raise serializers.ValidationError('Invalid phone or date of birth.')
        attrs['user'] = user
        return attrs
