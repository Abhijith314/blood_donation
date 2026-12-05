from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from accounts.views import LoginView, ProfileView, RefreshView, RegisterView
from core.views import DistrictList, HospitalList

urlpatterns = [
    path('admin/', admin.site.urls),
    path('healthz', lambda request: JsonResponse({'status': 'ok'})),
    path('api/v1/auth/register', RegisterView.as_view()),
    path('api/v1/auth/login', LoginView.as_view()),
    path('api/v1/auth/refresh', RefreshView.as_view()),
    path('api/v1/me', ProfileView.as_view()),
    path('api/v1/districts', DistrictList.as_view()),
    path('api/v1/hospitals', HospitalList.as_view()),
]
