from collections.abc import Mapping
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from core.models import Hospital
from .models import Requirement, RequirementNeed


class StrictInputMixin:
    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            raise serializers.ValidationError('Expected an object.')
        allowed = {name for name, field in self.fields.items() if not field.read_only}
        unknown = set(data) - allowed
        if unknown:
            raise serializers.ValidationError({name: 'This field cannot be supplied.' for name in unknown})
        return super().to_internal_value(data)


class NeedSerializer(StrictInputMixin, serializers.ModelSerializer):
    class Meta:
        model = RequirementNeed
        fields = ['donation_type', 'units_needed', 'units_fulfilled']
        read_only_fields = ['units_fulfilled']


class RequirementSerializer(StrictInputMixin, serializers.ModelSerializer):
    needs = NeedSerializer(many=True, allow_empty=False)
    hospital = serializers.PrimaryKeyRelatedField(queryset=Hospital.objects.filter(is_verified=True))
    hospital_name = serializers.CharField(source='hospital.name', read_only=True)

    class Meta:
        model = Requirement
        fields = ['id', 'patient_name', 'patient_id', 'case_details', 'patient_age', 'blood_group',
                  'hospital', 'hospital_name', 'bystander_name', 'contact_number', 'needed_by',
                  'needs', 'status', 'rejection_reason', 'created_at', 'reviewed_at']
        read_only_fields = ['id', 'status', 'rejection_reason', 'created_at', 'reviewed_at']

    def validate_needed_by(self, value):
        if value and value < timezone.localdate():
            raise serializers.ValidationError('Choose today or a future date.')
        return value

    def validate_needs(self, values):
        types = [value['donation_type'] for value in values]
        if len(types) != len(set(types)):
            raise serializers.ValidationError('Each donation type may appear only once.')
        return values

    @transaction.atomic
    def create(self, validated_data):
        needs = validated_data.pop('needs')
        requirement = Requirement.objects.create(created_by=self.context['request'].user, **validated_data)
        RequirementNeed.objects.bulk_create([RequirementNeed(requirement=requirement, **need) for need in needs])
        return requirement

    def to_representation(self, instance):
        data = super().to_representation(instance)
        user = self.context['request'].user
        if instance.created_by_id != user.pk and not (user.is_staff and user.has_perm('requirements.view_requirement')):
            # Approved summaries do not reveal patient identifiers, narrative or contacts.
            for name in ['patient_name', 'patient_id', 'case_details', 'patient_age', 'bystander_name', 'contact_number', 'rejection_reason']:
                data.pop(name, None)
        return data
