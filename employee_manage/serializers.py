# employee_manage/serializers.py
from rest_framework import serializers

from .models import (
    Department,
    Designation,
    Employee,
    EmployeeContact,
    EmployeeDocument,
    EmploymentHistory,
)


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = [
            "id", "branch", "name", "code", "description",
            "head", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "branch", "created_at", "updated_at"]


class DesignationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Designation
        fields = [
            "id", "branch", "department", "title", "code",
            "description", "grade", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "branch", "created_at", "updated_at"]


class EmployeeContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeContact
        fields = [
            "id", "employee", "name", "relationship", "phone",
            "alternate_phone", "email", "address",
            "is_primary", "is_emergency", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EmployeeDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeDocument
        fields = [
            "id", "employee", "document_type", "title", "file",
            "issue_date", "expiry_date", "document_number", "notes",
            "uploaded_by", "is_verified", "verified_by", "verified_at",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "uploaded_by", "verified_by", "verified_at",
            "created_at", "updated_at",
        ]


class EmploymentHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = EmploymentHistory
        fields = [
            "id", "employee", "event_type", "effective_date",
            "from_value", "to_value", "reason", "performed_by",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "performed_by", "created_at", "updated_at"]


class EmployeeSerializer(serializers.ModelSerializer):
    contacts = EmployeeContactSerializer(many=True, read_only=True)
    documents = EmployeeDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "employee_code", "user",
            "first_name", "middle_name", "last_name", "display_name",
            "date_of_birth", "gender", "marital_status", "nationality", "photo",
            "email", "personal_email", "phone", "alternate_phone",
            "address_line1", "address_line2", "city", "state", "country", "postal_code",
            "branch", "department", "designation", "job_title",
            "reporting_manager", "employment_type",
            "joining_date", "probation_end_date", "confirmation_date", "exit_date",
            "status", "is_active", "termination_reason", "notes",
            "contacts", "documents",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "branch", "display_name", "is_active",
            "created_at", "updated_at",
        ]

    def validate_department(self, value):
        if value is not None:
            user_branch = self.context["request"].user.profile.branch
            if value.branch_id != user_branch.id:
                raise serializers.ValidationError(
                    "Department does not belong to your branch."
                )
        return value

    def validate_designation(self, value):
        if value is not None:
            user_branch = self.context["request"].user.profile.branch
            if value.branch_id != user_branch.id:
                raise serializers.ValidationError(
                    "Designation does not belong to your branch."
                )
        return value

    def validate_reporting_manager(self, value):
        if value is not None:
            user_branch = self.context["request"].user.profile.branch
            if value.branch_id != user_branch.id:
                raise serializers.ValidationError(
                    "Reporting manager does not belong to your branch."
                )
        return value