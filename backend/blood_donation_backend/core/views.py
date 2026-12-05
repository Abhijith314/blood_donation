from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny
from .models import District, Hospital


class DistrictSerializer(serializers.ModelSerializer):
    class Meta:
        model = District
        fields = ['id', 'name']


class HospitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospital
        fields = ['id', 'name', 'district', 'address', 'is_verified']


class DistrictList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = DistrictSerializer
    queryset = District.objects.all()


class HospitalList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = HospitalSerializer

    def get_queryset(self):
        queryset = Hospital.objects.filter(is_verified=True)
        district = self.request.query_params.get('district')
        if district is not None:
            try:
                district = int(district)
                if not 0 < district <= 9223372036854775807:
                    raise ValueError
            except ValueError:
                raise serializers.ValidationError({'district': 'Use a positive district ID.'})
            queryset = queryset.filter(district_id=district)
        return queryset
