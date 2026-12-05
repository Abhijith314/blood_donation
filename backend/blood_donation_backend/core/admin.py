from django.contrib import admin
from .models import District, Hospital

admin.site.register(District)


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ['name', 'district', 'is_verified']
    list_filter = ['district', 'is_verified']
    search_fields = ['name']
