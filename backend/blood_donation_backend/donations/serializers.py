from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from accounts.models import User
from .models import Donation


class DonationSerializer(serializers.ModelSerializer):
    counted_in_prior = serializers.BooleanField(default=False)
    hospital_label = serializers.SerializerMethodField()

    class Meta:
        model = Donation
        fields = ['id', 'donation_date', 'donation_type', 'hospital', 'hospital_name_text',
                  'hospital_label', 'bp_systolic', 'bp_diastolic', 'weight_kg', 'hemoglobin',
                  'pulse', 'notes', 'source', 'counted_in_prior', 'created_at']
        read_only_fields = ['id', 'source', 'created_at']

    def get_hospital_label(self, obj):
        return obj.hospital.name if obj.hospital_id else obj.hospital_name_text

    def validate(self, attrs):
        user = self.context['request'].user
        date = attrs['donation_date']
        if date > timezone.localdate() or date < user.date_of_birth:
            raise serializers.ValidationError({'donation_date': 'Use a date after birth and no later than today.'})
        if attrs.get('counted_in_prior') and date > timezone.localtime(user.date_joined).date():
            raise serializers.ValidationError({'counted_in_prior': 'Registration counts cover donations made before joining.'})
        systolic, diastolic = attrs.get('bp_systolic'), attrs.get('bp_diastolic')
        if (systolic is None) != (diastolic is None):
            raise serializers.ValidationError({'bp_systolic': 'Enter both blood pressure values or leave both blank.'})
        if systolic is not None and systolic <= diastolic:
            raise serializers.ValidationError({'bp_systolic': 'Systolic must be greater than diastolic.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        # Serialize baseline transfers and date updates for concurrent submissions.
        user = User.objects.select_for_update().get(pk=self.context['request'].user.pk)
        if validated_data.get('counted_in_prior'):
            field = f"prior_{validated_data['donation_type'].lower()}_count"
            remaining = getattr(user, field)
            if not remaining:
                raise serializers.ValidationError({'counted_in_prior': 'No unrecorded registration count remains for this donation type.'})
            setattr(user, field, remaining - 1)
        donation = Donation.objects.create(donor=user, **validated_data)
        if not user.last_donated_on or donation.donation_date > user.last_donated_on:
            user.last_donated_on = donation.donation_date
        user.save(update_fields=['prior_blood_count', 'prior_sdp_count', 'prior_wbc_count', 'last_donated_on'])
        return donation
