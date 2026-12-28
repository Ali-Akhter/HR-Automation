
from celery import shared_task
from django.db import transaction

from .models import (
    Application,
    ApplicationStatus,
    ApplicationStatusHistory,
    CVAnalysis,
)
from .services.cv_screening import screen_cv


def update_application_status(application, new_status, reason):
    """Update the application status and record its history."""

    with transaction.atomic():
        application = Application.objects.select_for_update().get(
            pk=application.pk
        )

        old_status = application.status

        if old_status == new_status:
            return application

        application.status = new_status
        application.save(update_fields=["status", "updated_at"])

        ApplicationStatusHistory.objects.create(
            application=application,
            old_status=old_status,
            new_status=new_status,
            changed_by=None,
            reason=reason,
        )

        return application


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def screen_application_cv(self, application_id):
    try:
        application = Application.objects.get(pk=application_id)

        # Step 1: Mark the application as processing.
        update_application_status(
            application,
            ApplicationStatus.CV_PROCESSING,
            "CV screening started by background worker.",
        )

        # Step 2: Run the existing AI screening service.
        screen_cv(application)

        # Step 3: Read the analysis saved by screen_cv().
        analysis = CVAnalysis.objects.filter(
            application=application
        ).latest("created_at")

        # Step 4: Map the AI recommendation to the next application status.
        status_mapping = {
            "pass": ApplicationStatus.SLOT_SELECTION,
            "fail": ApplicationStatus.CV_REJECTED,
            "review": ApplicationStatus.CV_REVIEW,
        }

        new_status = status_mapping.get(analysis.recommendation)

        if new_status is None:
            raise ValueError(
                f"Unexpected CV recommendation: {analysis.recommendation}"
            )

        # Step 5: Save the final application status and its history.
        update_application_status(
            application,
            new_status,
            f"CV screening completed. AI recommendation: "
            f"{analysis.recommendation}.",
        )

        return {
            "application_id": str(application_id),
            "analysis_id": str(analysis.id),
            "application_status": new_status,
            "recommendation": analysis.recommendation,
        }

    except Exception as exc:
        # Retry temporary screening or database failures.
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc)

        # After all retries fail, send the application for human review.
        try:
            application = Application.objects.get(pk=application_id)

            update_application_status(
                application,
                ApplicationStatus.CV_REVIEW,
                f"Automated CV screening failed after retries: {exc}. "
                "Manual review is required.",
            )
        except Exception:
            # Preserve the original task failure in Celery's logs.
            raise exc

        raise
