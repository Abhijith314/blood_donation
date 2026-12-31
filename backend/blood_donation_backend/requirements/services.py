from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Requirement, RequirementReview


def can_review(user):
    return user.is_active and user.is_staff and user.has_perm('requirements.change_requirement')


@transaction.atomic
def review_requirement(*, requirement_id, reviewer, action, bystander_verified=False, hospital_verified=False, notes=''):
    if not can_review(reviewer):
        raise PermissionDenied('Only authorized coordinators can review requests.')
    requirement = Requirement.objects.select_for_update().select_related('hospital').get(pk=requirement_id)
    if requirement.status != Requirement.Status.PENDING:
        raise ValidationError('This request has already been reviewed. Refresh the page.')
    if action not in (Requirement.Status.APPROVED, Requirement.Status.REJECTED):
        raise ValidationError('Choose approve or reject.')
    notes = notes.strip()
    if len(notes) > 2000:
        raise ValidationError('Review notes must be at most 2000 characters.')
    if action == Requirement.Status.REJECTED and not notes:
        raise ValidationError('A rejection reason is required.')
    if action == Requirement.Status.APPROVED:
        if not bystander_verified or not hospital_verified:
            raise ValidationError('Confirm verification with both the bystander and hospital before approval.')
        if not requirement.hospital.is_verified:
            raise ValidationError('The hospital must be verified in the hospital directory.')
        if requirement.needed_by and requirement.needed_by < timezone.localdate():
            raise ValidationError('The needed-by date has passed. Reject this request and ask for a new submission.')
        if not requirement.needs.exists():
            raise ValidationError('A request must have at least one donation need.')
    now = timezone.now()
    requirement.status = action
    requirement.reviewed_by = reviewer
    requirement.reviewed_at = now
    requirement.rejection_reason = notes if action == Requirement.Status.REJECTED else ''
    if action == Requirement.Status.APPROVED:
        requirement.approved_by = reviewer
        requirement.approved_at = now
    requirement.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'rejection_reason', 'approved_by', 'approved_at'])
    RequirementReview.objects.create(requirement=requirement, reviewer=reviewer, action=action,
                                     bystander_verified=bystander_verified, hospital_verified=hospital_verified, notes=notes)
    return requirement
