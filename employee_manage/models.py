# employee_manage/models.py
import uuid

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


# ---------------------------------------------------------------------------
# Abstract base model — UUID primary key + audit timestamps
# ---------------------------------------------------------------------------
class TimeStampedModel(models.Model):
    """
    Abstract base with auto-generated UUID primary key and audit timestamps.

    The UUID is assigned automatically:
      - On instantiation via ``default=uuid.uuid4``
      - On save() as a safety net (in case a subclass sets id=None explicitly)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_("ID"),
    )
    created_at = models.DateTimeField(
        auto_now_add=True, db_index=True, verbose_name=_("Created at")
    )
    updated_at = models.DateTimeField(
        auto_now=True, verbose_name=_("Updated at")
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        # Safety net: guarantee a UUID exists before persisting.
        if not self.id:
            self.id = uuid.uuid4()
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Choices
# ---------------------------------------------------------------------------
class EmployeeStatus(models.TextChoices):
    ACTIVE = "active", _("Active")
    INACTIVE = "inactive", _("Inactive")
    TERMINATED = "terminated", _("Terminated")
    ON_LEAVE = "on_leave", _("On Leave")
    PROBATION = "probation", _("Probation")


class EmploymentType(models.TextChoices):
    FULL_TIME = "full_time", _("Full Time")
    PART_TIME = "part_time", _("Part Time")
    CONTRACT = "contract", _("Contract")
    INTERN = "intern", _("Intern")
    CONSULTANT = "consultant", _("Consultant")


class Gender(models.TextChoices):
    MALE = "male", _("Male")
    FEMALE = "female", _("Female")
    OTHER = "other", _("Other")
    PREFER_NOT_TO_SAY = "prefer_not_to_say", _("Prefer not to say")


class MaritalStatus(models.TextChoices):
    SINGLE = "single", _("Single")
    MARRIED = "married", _("Married")
    DIVORCED = "divorced", _("Divorced")
    WIDOWED = "widowed", _("Widowed")


class DocumentType(models.TextChoices):
    CNIC = "cnic", _("CNIC / National ID")
    PASSPORT = "passport", _("Passport")
    DRIVING_LICENSE = "driving_license", _("Driving License")
    DEGREE = "degree", _("Degree / Certificate")
    EXPERIENCE_LETTER = "experience_letter", _("Experience Letter")
    OFFER_LETTER = "offer_letter", _("Offer Letter")
    CONTRACT = "contract", _("Employment Contract")
    MEDICAL = "medical", _("Medical Report")
    OTHER = "other", _("Other")


class RelationshipType(models.TextChoices):
    SPOUSE = "spouse", _("Spouse")
    PARENT = "parent", _("Parent")
    SIBLING = "sibling", _("Sibling")
    CHILD = "child", _("Child")
    GUARDIAN = "guardian", _("Guardian")
    FRIEND = "friend", _("Friend")
    OTHER = "other", _("Other")


# ---------------------------------------------------------------------------
# Department
# ---------------------------------------------------------------------------
class Department(TimeStampedModel):
    """Department belongs to a specific branch (tenant-scoped)."""

    branch = models.ForeignKey(
        "org_tenant.Branch",
        on_delete=models.CASCADE,
        related_name="departments",
        verbose_name=_("Branch"),
    )
    name = models.CharField(max_length=150, verbose_name=_("Name"))
    code = models.CharField(max_length=20, verbose_name=_("Code"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    head = models.ForeignKey(
        "employee_manage.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="headed_departments",
        help_text="Current department head.",
        verbose_name=_("Head"),
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Is active"))

    class Meta:
        verbose_name = _("Department")
        verbose_name_plural = _("Departments")
        unique_together = ("branch", "code")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["branch", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.branch})"


# ---------------------------------------------------------------------------
# Designation (Job Title)
# ---------------------------------------------------------------------------
class Designation(TimeStampedModel):
    """Job titles scoped to a branch/department."""

    branch = models.ForeignKey(
        "org_tenant.Branch",
        on_delete=models.CASCADE,
        related_name="designations",
        verbose_name=_("Branch"),
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="designations",
        verbose_name=_("Department"),
    )
    title = models.CharField(max_length=150, verbose_name=_("Title"))
    code = models.CharField(max_length=20, blank=True, verbose_name=_("Code"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    grade = models.CharField(max_length=20, blank=True, verbose_name=_("Grade"))
    is_active = models.BooleanField(default=True, verbose_name=_("Is active"))

    class Meta:
        verbose_name = _("Designation")
        verbose_name_plural = _("Designations")
        unique_together = ("branch", "title")
        ordering = ["title"]

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# Employee
# ---------------------------------------------------------------------------
class Employee(TimeStampedModel):
    """
    Core employee profile.

    - Linked to an auth user (optional, but recommended for self-service).
    - Branch is a required FK — this drives tenant isolation.
    - Soft-delete via status flags (activate / deactivate / terminate).
    - Auto-generated UUID primary key (inherited from TimeStampedModel).
    """

    # --- Identity ---------------------------------------------------------
    employee_code = models.CharField(
        max_length=30,
        unique=True,
        help_text="Company-wide unique employee ID, e.g. EMP-000123.",
        verbose_name=_("Employee code"),
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_profile",
        verbose_name=_("User account"),
    )

    first_name = models.CharField(max_length=100, verbose_name=_("First name"))
    middle_name = models.CharField(max_length=100, blank=True, verbose_name=_("Middle name"))
    last_name = models.CharField(max_length=100, verbose_name=_("Last name"))
    display_name = models.CharField(max_length=255, blank=True, verbose_name=_("Display name"))

    date_of_birth = models.DateField(null=True, blank=True, verbose_name=_("Date of birth"))
    gender = models.CharField(
        max_length=20, choices=Gender.choices, blank=True, verbose_name=_("Gender")
    )
    marital_status = models.CharField(
        max_length=20, choices=MaritalStatus.choices, blank=True,
        verbose_name=_("Marital status"),
    )
    nationality = models.CharField(max_length=100, blank=True, verbose_name=_("Nationality"))

    photo = models.ImageField(
        upload_to="employees/photos/", null=True, blank=True, verbose_name=_("Photo")
    )

    # --- Contact ----------------------------------------------------------
    email = models.EmailField(blank=True, verbose_name=_("Work email"))
    personal_email = models.EmailField(blank=True, verbose_name=_("Personal email"))
    phone = models.CharField(
        max_length=20,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\+?[0-9\s\-]{7,20}$",
                message="Enter a valid phone number.",
            )
        ],
        verbose_name=_("Phone"),
    )
    alternate_phone = models.CharField(max_length=20, blank=True, verbose_name=_("Alternate phone"))
    address_line1 = models.CharField(max_length=255, blank=True, verbose_name=_("Address line 1"))
    address_line2 = models.CharField(max_length=255, blank=True, verbose_name=_("Address line 2"))
    city = models.CharField(max_length=100, blank=True, verbose_name=_("City"))
    state = models.CharField(max_length=100, blank=True, verbose_name=_("State"))
    country = models.CharField(max_length=100, blank=True, verbose_name=_("Country"))
    postal_code = models.CharField(max_length=20, blank=True, verbose_name=_("Postal code"))

    # --- Employment -------------------------------------------------------
    branch = models.ForeignKey(
        "org_tenant.Branch",
        on_delete=models.PROTECT,
        related_name="employees",
        help_text="Branch the employee belongs to.",
        verbose_name=_("Branch"),
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="employees",
        null=True,
        blank=True,
        verbose_name=_("Department"),
    )
    designation = models.ForeignKey(
        Designation,
        on_delete=models.SET_NULL,
        related_name="employees",
        null=True,
        blank=True,
        verbose_name=_("Designation"),
    )
    job_title = models.CharField(
        max_length=150,
        blank=True,
        help_text="Free-text title fallback if no Designation is set.",
        verbose_name=_("Job title"),
    )
    reporting_manager = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subordinates",
        verbose_name=_("Reporting manager"),
    )
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
        verbose_name=_("Employment type"),
    )
    joining_date = models.DateField(verbose_name=_("Joining date"))
    probation_end_date = models.DateField(null=True, blank=True, verbose_name=_("Probation end date"))
    confirmation_date = models.DateField(null=True, blank=True, verbose_name=_("Confirmation date"))
    exit_date = models.DateField(null=True, blank=True, verbose_name=_("Exit date"))

    # --- Status -----------------------------------------------------------
    status = models.CharField(
        max_length=20,
        choices=EmployeeStatus.choices,
        default=EmployeeStatus.PROBATION,
        db_index=True,
        verbose_name=_("Status"),
    )
    is_active = models.BooleanField(default=True, db_index=True, verbose_name=_("Is active"))
    termination_reason = models.TextField(blank=True, verbose_name=_("Termination reason"))
    notes = models.TextField(blank=True, verbose_name=_("Notes"))

    class Meta:
        verbose_name = _("Employee")
        verbose_name_plural = _("Employees")
        ordering = ["first_name", "last_name"]
        indexes = [
            models.Index(fields=["branch", "status"]),
            models.Index(fields=["branch", "is_active"]),
            models.Index(fields=["department", "status"]),
            models.Index(fields=["joining_date"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(exit_date__isnull=True)
                | models.Q(exit_date__gte=models.F("joining_date")),
                name="exit_date_after_joining_date",
            ),
        ]
    def __str__(self):
        return f"{self.employee_code} — {self.full_name}"

    # --- Convenience properties ------------------------------------------
    @property
    def full_name(self):
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p).strip()

    def save(self, *args, **kwargs):
        if not self.display_name:
            self.display_name = self.full_name
        super().save(*args, **kwargs)

    # --- State transitions ------------------------------------------------
    def activate(self, effective_date=None):
        """Reactivate a deactivated employee."""
        self.status = EmployeeStatus.ACTIVE
        self.is_active = True
        self.exit_date = None
        self.termination_reason = ""
        self.save(
            update_fields=[
                "status",
                "is_active",
                "exit_date",
                "termination_reason",
                "updated_at",
            ]
        )

    def deactivate(self, reason=""):
        """Temporarily deactivate (e.g. long leave, suspension)."""
        self.status = EmployeeStatus.INACTIVE
        self.is_active = False
        if reason:
            self.notes = f"{self.notes}\n[Deactivated] {reason}".strip()
        self.save(update_fields=["status", "is_active", "notes", "updated_at"])

    def terminate(self, reason="", exit_date=None):
        """Permanently terminate employment."""
        self.status = EmployeeStatus.TERMINATED
        self.is_active = False
        self.exit_date = exit_date or timezone.localdate()
        self.termination_reason = reason
        self.save(
            update_fields=[
                "status",
                "is_active",
                "exit_date",
                "termination_reason",
                "updated_at",
            ]
        )


# ---------------------------------------------------------------------------
# Employee Contact (additional / emergency contacts)
# ---------------------------------------------------------------------------
class EmployeeContact(TimeStampedModel):
    """Generic contact tied to an employee (personal or emergency)."""

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="contacts",
        verbose_name=_("Employee"),
    )
    name = models.CharField(max_length=150, verbose_name=_("Name"))
    relationship = models.CharField(
        max_length=20, choices=RelationshipType.choices, verbose_name=_("Relationship")
    )
    phone = models.CharField(max_length=20, verbose_name=_("Phone"))
    alternate_phone = models.CharField(max_length=20, blank=True, verbose_name=_("Alternate phone"))
    email = models.EmailField(blank=True, verbose_name=_("Email"))
    address = models.TextField(blank=True, verbose_name=_("Address"))
    is_primary = models.BooleanField(default=False, verbose_name=_("Is primary"))
    is_emergency = models.BooleanField(default=False, db_index=True, verbose_name=_("Is emergency"))

    class Meta:
        verbose_name = _("Employee Contact")
        verbose_name_plural = _("Employee Contacts")
        ordering = ["-is_emergency", "-is_primary", "name"]
        indexes = [
            models.Index(fields=["employee", "is_emergency"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_relationship_display()})"


# ---------------------------------------------------------------------------
# Employee Document
# ---------------------------------------------------------------------------
class EmployeeDocument(TimeStampedModel):
    """Documents attached to an employee (CNIC, degree, contract, etc.)."""

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name=_("Employee"),
    )
    document_type = models.CharField(
        max_length=30, choices=DocumentType.choices, verbose_name=_("Document type")
    )
    title = models.CharField(max_length=200, blank=True, verbose_name=_("Title"))
    file = models.FileField(upload_to="employees/documents/%Y/%m/", verbose_name=_("File"))
    issue_date = models.DateField(null=True, blank=True, verbose_name=_("Issue date"))
    expiry_date = models.DateField(null=True, blank=True, verbose_name=_("Expiry date"))
    document_number = models.CharField(max_length=100, blank=True, verbose_name=_("Document number"))
    notes = models.TextField(blank=True, verbose_name=_("Notes"))
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_employee_documents",
        verbose_name=_("Uploaded by"),
    )
    is_verified = models.BooleanField(default=False, verbose_name=_("Is verified"))
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_employee_documents",
        verbose_name=_("Verified by"),
    )
    verified_at = models.DateTimeField(null=True, blank=True, verbose_name=_("Verified at"))

    class Meta:
        verbose_name = _("Employee Document")
        verbose_name_plural = _("Employee Documents")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "document_type"]),
            models.Index(fields=["expiry_date"]),
        ]

    def __str__(self):
        label = self.title or self.get_document_type_display()
        return f"{self.employee.employee_code} — {label}"

    @property
    def is_expired(self):
        if not self.expiry_date:
            return False
        return self.expiry_date < timezone.localdate()


# ---------------------------------------------------------------------------
# Employment History (audit trail of status / designation changes)
# ---------------------------------------------------------------------------
class EmploymentHistory(TimeStampedModel):
    """
    Audit trail for status changes, transfers, promotions, terminations.
    Useful for HR reporting and compliance.
    """

    class EventType(models.TextChoices):
        HIRED = "hired", _("Hired")
        PROMOTED = "promoted", _("Promoted")
        TRANSFERRED = "transferred", _("Transferred")
        DESIGNATION_CHANGED = "designation_changed", _("Designation Changed")
        DEPARTMENT_CHANGED = "department_changed", _("Department Changed")
        BRANCH_CHANGED = "branch_changed", _("Branch Changed")
        DEACTIVATED = "deactivated", _("Deactivated")
        ACTIVATED = "activated", _("Activated")
        TERMINATED = "terminated", _("Terminated")
        OTHER = "other", _("Other")

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="history",
        verbose_name=_("Employee"),
    )
    event_type = models.CharField(
        max_length=30, choices=EventType.choices, verbose_name=_("Event type")
    )
    effective_date = models.DateField(
        default=timezone.localdate, verbose_name=_("Effective date")
    )
    from_value = models.JSONField(default=dict, blank=True, verbose_name=_("From value"))
    to_value = models.JSONField(default=dict, blank=True, verbose_name=_("To value"))
    reason = models.TextField(blank=True, verbose_name=_("Reason"))
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_history_actions",
        verbose_name=_("Performed by"),
    )

    class Meta:
        verbose_name = _("Employment History")
        verbose_name_plural = _("Employment Histories")
        ordering = ["-effective_date", "-created_at"]
        indexes = [
            models.Index(fields=["employee", "event_type"]),
        ]

    def __str__(self):
        return f"{self.employee.employee_code} — {self.get_event_type_display()}"