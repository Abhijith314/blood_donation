from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from .forms import CreateRequestForm, ReviewRequestForm
from .models import Requirement, RequirementNeed, RequirementReview
from .services import can_review, review_requirement


class NeedInline(admin.TabularInline):
    model = RequirementNeed
    fields = readonly_fields = ['donation_type', 'units_needed', 'units_fulfilled']
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class ReviewInline(admin.TabularInline):
    model = RequirementReview
    fields = readonly_fields = ['reviewer', 'action', 'bystander_verified', 'hospital_verified', 'notes', 'created_at']
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Requirement)
class RequirementAdmin(admin.ModelAdmin):
    list_display = ['id', 'blood_group', 'hospital', 'status', 'needed_by', 'created_at', 'review_link']
    list_filter = ['status', 'blood_group', 'hospital__district', 'needs__donation_type']
    search_fields = ['patient_name', 'patient_id', 'bystander_name']
    list_select_related = ['hospital']
    readonly_fields = [field.name for field in Requirement._meta.fields] + ['review_link']
    inlines = [NeedInline, ReviewInline]
    actions = None

    @admin.display(description='Review')
    def review_link(self, obj):
        if obj.status == Requirement.Status.PENDING:
            return format_html('<a href="{}">Verify and review</a>', reverse('admin:requirements_requirement_review', args=[obj.pk]))
        return 'Review complete'

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        return [path('<int:object_id>/review/', self.admin_site.admin_view(self.review_view), name='requirements_requirement_review')] + super().get_urls()

    def add_view(self, request, form_url='', extra_context=None):
        if not self.has_add_permission(request):
            raise PermissionDenied
        form = CreateRequestForm(request.POST if request.method == 'POST' else None, request=request)
        if request.method == 'POST' and form.is_valid():
            obj = form.save()
            self.log_addition(request, obj, 'Created a pending blood request.')
            messages.success(request, 'Request created as PENDING. Verify it before approval.')
            return redirect('admin:requirements_requirement_change', obj.pk)
        context = {**self.admin_site.each_context(request), 'opts': self.model._meta,
                   'title': 'Raise blood request', 'form': form, 'submit_label': 'Create pending request'}
        return TemplateResponse(request, 'admin/requirements/request_form.html', context)

    def review_view(self, request, object_id):
        if not can_review(request.user):
            raise PermissionDenied
        obj = get_object_or_404(Requirement.objects.select_related('hospital', 'created_by').prefetch_related('needs'), pk=object_id)
        form = ReviewRequestForm(request.POST if request.method == 'POST' else None)
        if request.method == 'POST' and form.is_valid():
            try:
                obj = review_requirement(requirement_id=obj.pk, reviewer=request.user, **form.cleaned_data)
            except ValidationError as error:
                form.add_error(None, error)
            else:
                self.log_change(request, obj, f'Request {obj.status.lower()} through verification workflow.')
                messages.success(request, f'Request #{obj.pk} {obj.status.lower()}.')
                return redirect('admin:requirements_requirement_change', obj.pk)
        context = {**self.admin_site.each_context(request), 'opts': self.model._meta,
                   'title': f'Verify request #{obj.pk}', 'form': form, 'requirement': obj,
                   'submit_label': 'Record review', 'review_complete': obj.status != Requirement.Status.PENDING}
        return TemplateResponse(request, 'admin/requirements/request_form.html', context)


admin.site.site_header = 'BDK coordinator administration'
admin.site.site_title = 'BDK administration'
admin.site.index_title = 'Requests, donors and hospitals'
