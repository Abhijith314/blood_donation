from django import forms
from accounts.models import BLOOD_GROUPS
from core.models import Hospital
from .models import Requirement
from .serializers import RequirementSerializer


class CreateRequestForm(forms.Form):
    patient_name = forms.CharField(max_length=100)
    patient_id = forms.CharField(max_length=50, label='Hospital patient / IP number')
    case_details = forms.CharField(max_length=4000, widget=forms.Textarea)
    patient_age = forms.IntegerField(min_value=0, max_value=120, required=False)
    blood_group = forms.ChoiceField(choices=BLOOD_GROUPS)
    hospital = forms.ModelChoiceField(queryset=Hospital.objects.filter(is_verified=True))
    bystander_name = forms.CharField(max_length=100)
    contact_number = forms.CharField(max_length=16, help_text='International format, for example +919876543210.')
    needed_by = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    blood_units = forms.IntegerField(min_value=0, max_value=1000, initial=0, help_text='Zero means this type is not needed.')
    sdp_units = forms.IntegerField(min_value=0, max_value=1000, initial=0)
    wbc_units = forms.IntegerField(min_value=0, max_value=1000, initial=0)

    def __init__(self, *args, request, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        payload = {key: value for key, value in data.items() if not key.endswith('_units')}
        payload['hospital'] = data['hospital'].pk
        payload['needs'] = [{'donation_type': kind, 'units_needed': data[field]} for kind, field in
                            [('BLOOD', 'blood_units'), ('SDP', 'sdp_units'), ('WBC', 'wbc_units')] if data[field]]
        self.serializer = RequirementSerializer(data=payload, context={'request': self.request})
        if not self.serializer.is_valid():
            raise forms.ValidationError(str(self.serializer.errors))
        return data

    def save(self):
        return self.serializer.save()


class ReviewRequestForm(forms.Form):
    action = forms.ChoiceField(choices=[(Requirement.Status.APPROVED, 'Approve'), (Requirement.Status.REJECTED, 'Reject')], widget=forms.RadioSelect)
    bystander_verified = forms.BooleanField(required=False, label='I contacted the bystander and verified the request.')
    hospital_verified = forms.BooleanField(required=False, label='I confirmed the patient and required units with the hospital.')
    notes = forms.CharField(required=False, max_length=2000, widget=forms.Textarea, label='Review notes / rejection reason', help_text='Required for rejection. Rejection reasons are visible to the person who submitted the request.')
