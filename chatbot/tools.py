# chatbot/tools.py
from django.db import transaction
from django.db.models import Q
from employee_manage.models import Department, Designation, Employee
from employee_manage.serializers import EmployeeSerializer
from employee_manage.views import get_user_branch

# ---------------------------------------------------------------------------
# Field allowlists
# ---------------------------------------------------------------------------
UPDATABLE_FIELDS = {
    "first_name", "middle_name", "last_name",
    "date_of_birth", "gender", "marital_status", "nationality",
    "email", "personal_email", "phone", "alternate_phone",
    "address_line1", "address_line2", "city", "state", "country", "postal_code",
    "department", "designation", "job_title", "reporting_manager",
    "employment_type",
    "joining_date", "probation_end_date", "confirmation_date", "exit_date",
    "status", "termination_reason", "notes",
}

PROTECTED_FIELDS = {
    "id", "employee_code", "branch", "display_name", "is_active",
    "user", "created_at", "updated_at", "contacts", "documents",
}

# Fields that can be given as a name string and resolved to a UUID.
FK_NAME_FIELDS = {"department", "designation", "reporting_manager"}


# ---------------------------------------------------------------------------
# Branch-scoped queryset — mirrors EmployeeViewSet.get_queryset()
# ---------------------------------------------------------------------------
def _employee_queryset_for(request):
    branch = get_user_branch(request.user)
    return Employee.objects.filter(branch=branch).filter(
        Q(department__isnull=True) | Q(department__branch=branch)
    )


# ---------------------------------------------------------------------------
# Foreign-key resolvers
# ---------------------------------------------------------------------------
def _resolve_department(request, name: str):
    qs = Department.objects.filter(
        branch=get_user_branch(request.user), name__iexact=name.strip()
    )
    count = qs.count()
    if count == 0:
        return None, f"Department '{name}' not found in your branch."
    if count > 1:
        return None, f"Multiple departments match '{name}'. Please specify the department code."
    return str(qs.first().id), None


def _resolve_designation(request, name: str):
    qs = Designation.objects.filter(
        branch=get_user_branch(request.user), title__iexact=name.strip()
    )
    count = qs.count()
    if count == 0:
        return None, f"Designation '{name}' not found in your branch."
    if count > 1:
        return None, f"Multiple designations match '{name}'. Please specify the designation code or department."
    return str(qs.first().id), None


def _resolve_employee(request, name: str):
    qs = _employee_queryset_for(request).filter(
        Q(first_name__iexact=name.strip())
        | Q(last_name__iexact=name.strip())
        | Q(display_name__iexact=name.strip())
    )
    count = qs.count()
    if count == 0:
        return None, f"Employee '{name}' not found in your branch."
    if count > 1:
        return None, f"Multiple employees match '{name}'. Please specify the employee code."
    return str(qs.first().id), None


FK_RESOLVERS = {
    "department": _resolve_department,
    "designation": _resolve_designation,
    "reporting_manager": _resolve_employee,
}


# ---------------------------------------------------------------------------
# Tool: search_employees
# ---------------------------------------------------------------------------
def search_employees(request, name: str) -> dict:
    qs = _employee_queryset_for(request).filter(
        Q(first_name__icontains=name)
        | Q(last_name__icontains=name)
        | Q(display_name__icontains=name)
    )[:10]
    if not qs:
        return {"matches": [], "message": f"No employee matching '{name}' found in your branch."}
    return {
        "matches": [
            {
                "employee_code": e.employee_code,
                "name": e.full_name,
                "department": e.department.name if e.department else None,
                "designation": e.designation.title if e.designation else None,
            }
            for e in qs
        ]
    }


# ---------------------------------------------------------------------------
# Tool: get_employee
# ---------------------------------------------------------------------------
def get_employee(request, employee_code: str) -> dict:
    try:
        emp = _employee_queryset_for(request).get(employee_code=employee_code)
    except Employee.DoesNotExist:
        return {"error": f"No employee with code '{employee_code}' in your branch."}
    return EmployeeSerializer(emp, context={"request": request}).data


# ---------------------------------------------------------------------------
# Tool: update_employee
# ---------------------------------------------------------------------------
def update_employee(request, employee_code: str, changes: dict) -> dict:
    if not isinstance(changes, dict) or not changes:
        return {"error": "No fields provided to update."}

    blocked = [k for k in changes if k in PROTECTED_FIELDS]
    if blocked:
        return {
            "error": f"Cannot update protected field(s): {', '.join(sorted(blocked))}."
        }

    unknown = [k for k in changes if k not in UPDATABLE_FIELDS]
    if unknown:
        return {
            "error": (
                f"Unknown or non-updatable field(s): {', '.join(sorted(unknown))}. "
                f"Allowed fields: {', '.join(sorted(UPDATABLE_FIELDS))}."
            )
        }

    # Resolve FK names -> UUIDs (if a name string was passed)
    resolved_changes = {}
    for field, value in changes.items():
        if field in FK_NAME_FIELDS and isinstance(value, str) and value.strip():
            resolver = FK_RESOLVERS[field]
            uuid_val, err = resolver(request, value)
            if err:
                return {"error": err}
            resolved_changes[field] = uuid_val
        else:
            resolved_changes[field] = value

    try:
        emp = _employee_queryset_for(request).get(employee_code=employee_code)
    except Employee.DoesNotExist:
        return {"error": f"No employee with code '{employee_code}' in your branch."}

    serializer = EmployeeSerializer(
        emp, data=resolved_changes, partial=True, context={"request": request}
    )
    if not serializer.is_valid():
        return {"error": "Validation failed.", "details": serializer.errors}

    with transaction.atomic():
        serializer.save()

    return {
        "success": True,
        "updated_fields": sorted(resolved_changes.keys()),
        "employee": serializer.data,
    }