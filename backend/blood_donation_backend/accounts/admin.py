from django.contrib import admin
from .models import User


@admin.register(User)
class DonorAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'blood_group', 'district', 'is_active']
    list_filter = ['blood_group', 'district', 'is_willing', 'whatsapp_opt_in']
    search_fields = ['name', 'phone']
    exclude = ['password', 'user_permissions', 'groups']
    readonly_fields = ['last_login', 'date_joined', 'role', 'is_staff', 'is_superuser']

    def has_add_permission(self, request):
        return False
