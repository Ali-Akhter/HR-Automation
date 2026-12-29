#cv_scans/models.py
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


# ---------------------------------------------------------------------------
# Abstract base models
# ---------------------------------------------------------------------------

class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(UUIDModel):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class JobStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    CLOSED = "closed", "Closed"


class QualificationLevel(models.TextChoices):
    NONE = "none", "No formal qualification"
    HIGH_SCHOOL = "high_school", "High School"
    DIPLOMA = "diploma", "Diploma"
    BACHELORS = "bachelors", "Bachelor's Degree"
    MASTERS = "masters", "Master's Degree"
    PHD = "phd", "PhD"


class ApplicationStatus(models.TextChoices):
    SUBMITTED = "submitted", "Submitted"
    CV_PROCESSING = "cv_processing", "CV Processing"
    CV_REVIEW = "cv_review", "CV Review Required"
    CV_REJECTED = "cv_rejected", "CV Rejected"
    SLOT_SELECTION = "slot_selection", "Selecting Interview Slot"
    AI_INTERVIEW = "ai_interview", "AI Interview"
    AI_REVIEW = "ai_review", "AI Interview Review"
    HR_QUEUE = "hr_queue", "Awaiting HR Interview"
    HR_INTERVIEW = "hr_interview", "HR Interview"
    HIRED = "hired", "Hired"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"


class ProcessingStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class CVRecommendation(models.TextChoices):
    PASS = "pass", "Pass"
    FAIL = "fail", "Fail"
    REVIEW = "review", "Review"


class InterviewType(models.TextChoices):
    AI = "ai", "AI"
    HR = "hr", "HR"


class SlotStatus(models.TextChoices):
    OPEN = "open", "Open"
    BOOKED = "booked", "Booked"
    BLOCKED = "blocked", "Blocked"


class InterviewStatus(models.TextChoices):
    SCHEDULED = "scheduled", "Scheduled"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"
    NO_SHOW = "no_show", "No Show"


class EvaluationRecommendation(models.TextChoices):
    RECOMMENDED = "recommended", "Recommended"
    NOT_RECOMMENDED = "not_recommended", "Not Recommended"
    REVIEW = "review", "Review"


class Speaker(models.TextChoices):
    AI = "ai", "AI"
    CANDIDATE = "candidate", "Candidate"


class HRQueueStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    REVIEWED = "reviewed", "Reviewed"
    SCHEDULED = "scheduled", "Scheduled"
    COMPLETED = "completed", "Completed"
    WITHDRAWN = "withdrawn", "Withdrawn"


class NotificationChannel(models.TextChoices):
    EMAIL = "email", "Email"
    WHATSAPP = "whatsapp", "WhatsApp"


class NotificationType(models.TextChoices):
    RECEIVED = "received", "Application Received"
    REJECTION = "rejection", "Rejection"
    SLOT_SELECTION = "slot_selection", "Slot Selection"
    INTERVIEW_CONFIRMATION = "interview_confirmation", "Interview Confirmation"
    HR_APPROVAL = "hr_approval", "HR Approval"


class NotificationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SENT = "sent", "Sent"
    DELIVERED = "delivered", "Delivered"
    FAILED = "failed", "Failed"


# ---------------------------------------------------------------------------
# File upload helpers
# ---------------------------------------------------------------------------

def cv_upload_path(instance, filename):
    return f"cvs/{instance.job_id}/{instance.candidate_id}/{filename}"


def interview_audio_upload_path(instance, filename):
    return f"interviews/{instance.interview_id}/audio/{filename}"


# ---------------------------------------------------------------------------
# 1. Job
# ---------------------------------------------------------------------------

class Job(TimeStampedModel):
    title = models.CharField(max_length=255)
    description = models.TextField()
    required_skills = models.JSONField(default=list, blank=True)
    minimum_experience_months = models.PositiveSmallIntegerField(default=0)
    minimum_qualification = models.CharField(
        max_length=20,
        choices=QualificationLevel.choices,
        default=QualificationLevel.NONE,
    )
    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.DRAFT,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_jobs",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# 2. Candidate
# ---------------------------------------------------------------------------

class Candidate(TimeStampedModel):
    full_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, unique=True, null=True, blank=True)

    class Meta:
        ordering = ["full_name"]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        if self.phone_number:
            # Keep digits and a leading "+" only
            cleaned = "".join(ch for ch in self.phone_number if ch.isdigit() or ch == "+")
            self.phone_number = cleaned or None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name


# ---------------------------------------------------------------------------
# 3. Application
# ---------------------------------------------------------------------------

class Application(TimeStampedModel):
    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    cv_file = models.FileField(upload_to=cv_upload_path)
    status = models.CharField(
        max_length=30,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.SUBMITTED,
        db_index=True,
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["candidate", "job"],
                name="unique_application_per_candidate_job",
            ),
        ]

    def __str__(self):
        return f"{self.candidate} → {self.job}"


# ---------------------------------------------------------------------------
# 4. CVAnalysis
# ---------------------------------------------------------------------------

class CVAnalysis(TimeStampedModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="cv_analyses",
    )
    extracted_text = models.TextField(blank=True)
    extracted_information = models.JSONField(default=dict, blank=True)
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    evidence = models.JSONField(default=list, blank=True)
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    recommendation = models.CharField(
        max_length=10,
        choices=CVRecommendation.choices,
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.PENDING,
        db_index=True,
    )
    model_name = models.CharField(max_length=100, blank=True)
    prompt_version = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["application", "status"]),
        ]

    def __str__(self):
        return f"CVAnalysis({self.application_id}, {self.status})"


# ---------------------------------------------------------------------------
# 5. InterviewSlot
# ---------------------------------------------------------------------------

class InterviewSlot(TimeStampedModel):
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    interview_type = models.CharField(max_length=10, choices=InterviewType.choices)
    status = models.CharField(
        max_length=10,
        choices=SlotStatus.choices,
        default=SlotStatus.OPEN,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_interview_slots",
    )

    class Meta:
        ordering = ["start_time"]
        indexes = [
            models.Index(fields=["interview_type", "status", "start_time"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="interview_slot_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.interview_type} slot {self.start_time:%Y-%m-%d %H:%M}"


# ---------------------------------------------------------------------------
# 6. Interview
# ---------------------------------------------------------------------------

class Interview(TimeStampedModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="interviews",
    )
    # OneToOne guarantees a slot can be booked by at most one interview.
    slot = models.OneToOneField(
        InterviewSlot,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interview",
    )
    interview_type = models.CharField(max_length=10, choices=InterviewType.choices)
    status = models.CharField(
        max_length=20,
        choices=InterviewStatus.choices,
        default=InterviewStatus.SCHEDULED,
        db_index=True,
    )
    meeting_id = models.CharField(max_length=255, blank=True)
    meeting_url = models.URLField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # One active AI interview and one active HR interview per application.
            models.UniqueConstraint(
                fields=["application", "interview_type"],
                condition=~Q(status=InterviewStatus.CANCELLED),
                name="one_active_interview_per_type_per_application",
            ),
            models.CheckConstraint(
                condition=Q(ended_at__isnull=True) | Q(started_at__isnull=True)
                | Q(ended_at__gte=F("started_at")),
                name="interview_end_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.interview_type} interview for {self.application_id}"


# ---------------------------------------------------------------------------
# 7. InterviewEvaluation
# ---------------------------------------------------------------------------

class InterviewEvaluation(TimeStampedModel):
    interview = models.OneToOneField(
        Interview,
        on_delete=models.CASCADE,
        related_name="evaluation",
    )
    transcript = models.TextField(blank=True)
    question_scores = models.JSONField(default=dict, blank=True)
    evidence = models.JSONField(default=list, blank=True)
    overall_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    recommendation = models.CharField(
        max_length=20,
        choices=EvaluationRecommendation.choices,
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.PENDING,
        db_index=True,
    )
    model_name = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Evaluation for {self.interview_id}"


# ---------------------------------------------------------------------------
# 8. HRQueue
# ---------------------------------------------------------------------------

class HRQueue(TimeStampedModel):
    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE,
        related_name="hr_queue_entry",
    )
    status = models.CharField(
        max_length=20,
        choices=HRQueueStatus.choices,
        default=HRQueueStatus.PENDING,
        db_index=True,
    )
    priority = models.PositiveSmallIntegerField(default=0)
    queued_at = models.DateTimeField(default=timezone.now)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_hr_queue_entries",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-priority", "queued_at"]
        verbose_name_plural = "HR queue"

    def __str__(self):
        return f"HR queue: {self.application_id} ({self.status})"


# ---------------------------------------------------------------------------
# 9. Notification
# ---------------------------------------------------------------------------

class Notification(TimeStampedModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    recipient = models.CharField(max_length=255)  # email address or phone number
    channel = models.CharField(max_length=10, choices=NotificationChannel.choices)
    notification_type = models.CharField(max_length=30, choices=NotificationType.choices)
    template_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=10,
        choices=NotificationStatus.choices,
        default=NotificationStatus.PENDING,
        db_index=True,
    )
    provider_message_id = models.CharField(max_length=255, blank=True)
    attempt_count = models.PositiveSmallIntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["application", "channel", "status"]),
        ]

    def __str__(self):
        return f"{self.channel} {self.notification_type} → {self.recipient}"


# ---------------------------------------------------------------------------
# 10. ApplicationStatusHistory
# ---------------------------------------------------------------------------

class ApplicationStatusHistory(UUIDModel):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    old_status = models.CharField(max_length=30, choices=ApplicationStatus.choices, blank=True)
    new_status = models.CharField(max_length=30, choices=ApplicationStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,  # null for automated changes
        related_name="application_status_changes",
    )
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "application status history"

    def __str__(self):
        return f"{self.application_id}: {self.old_status} → {self.new_status}"


# ---------------------------------------------------------------------------
# 11. InterviewMessage (optional for MVP)
# ---------------------------------------------------------------------------

class InterviewMessage(UUIDModel):
    interview = models.ForeignKey(
        Interview,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sequence_number = models.PositiveIntegerField()
    speaker = models.CharField(max_length=10, choices=Speaker.choices)
    message_text = models.TextField(blank=True)
    audio_file = models.FileField(
        upload_to=interview_audio_upload_path,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sequence_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["interview", "sequence_number"],
                name="unique_message_sequence_per_interview",
            ),
        ]

    def __str__(self):
        return f"{self.interview_id} #{self.sequence_number} ({self.speaker})"