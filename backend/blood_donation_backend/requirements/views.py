from django.db.models import Q
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination
from .models import Requirement
from .serializers import RequirementSerializer
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from .services import can_review, review_requirement


class RequestPagination(PageNumberPagination):
    page_size = 20


class RequirementCreateView(generics.CreateAPIView):
    serializer_class = RequirementSerializer


class MyRequirementsView(generics.ListAPIView):
    serializer_class = RequirementSerializer
    pagination_class = RequestPagination

    def get_queryset(self):
        return Requirement.objects.filter(created_by=self.request.user).select_related('hospital').prefetch_related('needs')


class RequirementDetailView(generics.RetrieveAPIView):
    serializer_class = RequirementSerializer

    def get_queryset(self):
        queryset = Requirement.objects.select_related('hospital').prefetch_related('needs')
        user = self.request.user
        if user.is_staff and user.has_perm('requirements.view_requirement'):
            return queryset
        return queryset.filter(Q(created_by=user) | Q(status=Requirement.Status.APPROVED))


class CanReview(BasePermission):
    def has_permission(self, request, view):
        return can_review(request.user)


class ReviewInput(serializers.Serializer):
    bystander_verified = serializers.BooleanField(default=False)
    hospital_verified = serializers.BooleanField(default=False)
    notes = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    rejection_reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class ReviewView(APIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [CanReview]
    action = None

    def post(self, request, pk):
        serializer = ReviewInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        notes = data.get('rejection_reason', '') if self.action == Requirement.Status.REJECTED else data.get('notes', '')
        try:
            obj = review_requirement(requirement_id=pk, reviewer=request.user, action=self.action,
                                     bystander_verified=data['bystander_verified'], hospital_verified=data['hospital_verified'], notes=notes)
        except Requirement.DoesNotExist:
            return Response({'detail': 'Request not found.'}, status=status.HTTP_404_NOT_FOUND)
        except DjangoValidationError as error:
            return Response({'detail': ' '.join(error.messages)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'id': obj.pk, 'status': obj.status})
