# employee_manage/views.py
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import (
    Department,
    Designation,
    Employee,
    EmployeeContact,
    EmployeeDocument,
    EmploymentHistory,
)
from .permissions import DjangoModelPermissionsWithView
from .serializers import (
    DepartmentSerializer,
    DesignationSerializer,
    EmployeeSerializer,
    EmployeeContactSerializer,
    EmployeeDocumentSerializer,
    EmploymentHistorySerializer,
)


def get_user_branch(user):
    """
    Fail-closed: returns the branch or raises PermissionDenied.
    """
    profile = getattr(user, "profile", None)
    if profile is None or profile.branch_id is None:
        raise PermissionDenied("User has no branch assignment.")
    return profile.branch


class BranchScopedQuerysetMixin:
    """
    Filters queryset by the authenticated user's branch.
    Subclasses must define `branch_field` (e.g. "branch" or "employee__branch").
    """
    branch_field = None

    def get_queryset(self):
        qs = super().get_queryset()
        branch = get_user_branch(self.request.user)
        return qs.filter(**{self.branch_field: branch})


class DepartmentViewSet(BranchScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissionsWithView]
    branch_field = "branch"

    def perform_create(self, serializer):
        serializer.save(branch=get_user_branch(self.request.user))


class DesignationViewSet(BranchScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = Designation.objects.all()
    serializer_class = DesignationSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissionsWithView]
    branch_field = "branch"

    def perform_create(self, serializer):
        serializer.save(branch=get_user_branch(self.request.user))


class EmployeeViewSet(BranchScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = Employee.objects.select_related(
        "branch", "department", "designation", "reporting_manager"
    ).prefetch_related("contacts", "documents")
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissionsWithView]
    branch_field = "branch"

    def perform_create(self, serializer):
        serializer.save(branch=get_user_branch(self.request.user))

    def perform_update(self, serializer):
        # Branch is read-only; no need to override
        serializer.save()

    def get_queryset(self):
        qs = super().get_queryset()
        branch = get_user_branch(self.request.user)

        # Tenant isolation: employee must belong to the user's branch.
        # NOTE: do NOT add `department__branch=branch` as a plain filter —
        # that is an INNER JOIN and would drop employees whose department
        # is NULL. Instead, allow NULL department, and only constrain the
        # department when it is set.
        return qs.filter(branch=branch).filter(
            Q(department__isnull=True) | Q(department__branch=branch)
        )


class EmployeeContactViewSet(BranchScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = EmployeeContact.objects.select_related("employee")
    serializer_class = EmployeeContactSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissionsWithView]
    branch_field = "employee__branch"

    def perform_create(self, serializer):
        employee = serializer.validated_data["employee"]
        branch = get_user_branch(self.request.user)
        if employee.branch_id != branch.id:
            raise PermissionDenied("Employee does not belong to your branch.")
        serializer.save()


class EmployeeDocumentViewSet(BranchScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = EmployeeDocument.objects.select_related("employee")
    serializer_class = EmployeeDocumentSerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissionsWithView]
    branch_field = "employee__branch"

    def perform_create(self, serializer):
        employee = serializer.validated_data["employee"]
        branch = get_user_branch(self.request.user)
        if employee.branch_id != branch.id:
            raise PermissionDenied("Employee does not belong to your branch.")
        serializer.save(uploaded_by=self.request.user)


class EmploymentHistoryViewSet(BranchScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    queryset = EmploymentHistory.objects.select_related("employee")
    serializer_class = EmploymentHistorySerializer
    permission_classes = [IsAuthenticated, DjangoModelPermissionsWithView]
    branch_field = "employee__branch"