from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from accounts.views import LoginView, ProfileView, RefreshView, RegisterView
from core.views import DistrictList, HospitalList
from donations.views import DonationListCreateView, DashboardView, HealthStatsView
from requirements.views import RequirementCreateView, MyRequirementsView, RequirementDetailView, ReviewView

urlpatterns = [
    path('api/v1/requirements/<int:pk>/approve', ReviewView.as_view(action='APPROVED')),
    path('api/v1/requirements/<int:pk>/reject', ReviewView.as_view(action='REJECTED')),
    path('api/v1/requirements', RequirementCreateView.as_view()),
    path('api/v1/me/requirements', MyRequirementsView.as_view()),
    path('api/v1/requirements/<int:pk>', RequirementDetailView.as_view()),
    path('api/v1/donations', DonationListCreateView.as_view()),
    path('api/v1/me/dashboard', DashboardView.as_view()),
    path('api/v1/me/health-stats', HealthStatsView.as_view()),
    path('admin/', admin.site.urls),
    path('healthz', lambda request: JsonResponse({'status': 'ok'})),
    path('api/v1/auth/register', RegisterView.as_view()),
    path('api/v1/auth/login', LoginView.as_view()),
    path('api/v1/auth/refresh', RefreshView.as_view()),
    path('api/v1/me', ProfileView.as_view()),
    path('api/v1/districts', DistrictList.as_view()),
    path('api/v1/hospitals', HospitalList.as_view()),
]
