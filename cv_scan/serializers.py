from django.db import transaction
from rest_framework import serializers

from .models import Job, Candidate, Application


def normalize_phone(value):
    if not value:
        return None
    cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+")
    return cleaned or None


class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = "__all__"


class CandidateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = "__all__"


class ApplicationSerializer(serializers.ModelSerializer):
    # Write-only fields used to find or create the candidate
    candidate_name = serializers.CharField(write_only=True, max_length=255)
    candidate_email = serializers.EmailField(write_only=True)
    candidate_phone = serializers.CharField(
        write_only=True, max_length=20, required=False, allow_blank=True
    )

    # Read-only nested output
    candidate = CandidateSerializer(read_only=True)

    job = serializers.PrimaryKeyRelatedField(queryset=Job.objects.all())
    cv_file = serializers.FileField()

    class Meta:
        model = Application
        fields = [
            "id",
            "job",
            "candidate",
            "candidate_name",
            "candidate_email",
            "candidate_phone",
            "cv_file",
            "status",
            "applied_at",
        ]
        read_only_fields = ["id", "status", "applied_at"]

    def validate_cv_file(self, file):
        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("CV must be 5 MB or smaller.")
        if not file.name.lower().endswith(".pdf"):
            raise serializers.ValidationError("Only PDF files are allowed.")
        return file

    def validate(self, attrs):
        email = attrs["candidate_email"].strip().lower()
        phone = normalize_phone(attrs.get("candidate_phone"))
        job = attrs["job"]

        attrs["candidate_email"] = email
        attrs["candidate_phone"] = phone

        if Application.objects.filter(job=job, candidate__email=email).exists():
            raise serializers.ValidationError(
                "This candidate has already applied for this job."
            )

        if phone and Candidate.objects.filter(phone_number=phone).exclude(email=email).exists():
            raise serializers.ValidationError(
                {"candidate_phone": "This phone number belongs to another candidate."}
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        email = validated_data.pop("candidate_email")
        name = validated_data.pop("candidate_name")
        phone = validated_data.pop("candidate_phone", None)

        candidate, _ = Candidate.objects.get_or_create(
            email=email,
            defaults={"full_name": name, "phone_number": phone},
        )

        # validated_data still contains "job" and "cv_file".
        # cv_upload_path uses job_id and candidate_id, both of which are set here.
        return Application.objects.create(candidate=candidate, **validated_data)