from django.db.models import Count
from django.db.models.functions import TruncMonth
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Donation, TYPES
from .serializers import DonationSerializer


class DonationPagination(PageNumberPagination):
    page_size = 20


class DonationListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DonationSerializer
    pagination_class = DonationPagination

    def get_queryset(self):
        return Donation.objects.filter(donor=self.request.user).select_related('hospital')


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        donations = Donation.objects.filter(donor=request.user)
        recorded = {row['donation_type']: row['count'] for row in donations.values('donation_type').annotate(count=Count('id'))}
        prior = {key: getattr(request.user, f'prior_{key.lower()}_count') for key, _ in TYPES}
        monthly = {}
        for row in donations.annotate(month=TruncMonth('donation_date')).values('month', 'donation_type').annotate(count=Count('id')).order_by('month'):
            month = row['month'].strftime('%Y-%m')
            monthly.setdefault(month, {'month': month, 'BLOOD': 0, 'SDP': 0, 'WBC': 0})[row['donation_type']] = row['count']
        return Response({'totals': {key: prior[key] + recorded.get(key, 0) for key, _ in TYPES},
                         'unrecorded_prior': prior, 'recorded_count': sum(recorded.values()),
                         'last_donated_on': request.user.last_donated_on, 'monthly': list(monthly.values())})


class HealthStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = list(Donation.objects.filter(donor=request.user).order_by('-donation_date', '-id').values(
            'id', 'donation_date', 'weight_kg', 'bp_systolic', 'bp_diastolic', 'hemoglobin', 'pulse')[:100])
        return Response(list(reversed(rows)))
