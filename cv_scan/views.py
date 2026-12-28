
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Job, Application
from .serializers import JobSerializer, ApplicationSerializer
from .services.cv_screening import screen_cv
from django.db import transaction
from .tasks import screen_application_cv

class JobListCreateView(generics.ListCreateAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [AllowAny]


class JobDetailView(generics.RetrieveAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [AllowAny]



class ApplicationListCreateView(generics.ListCreateAPIView):
    queryset = Application.objects.select_related(
        "candidate", "job"
    ).all()

    serializer_class = ApplicationSerializer
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Save the application and uploaded CV in PostgreSQL.
        application = serializer.save()

        # Queue screening after the database transaction commits.
        transaction.on_commit(
            lambda: screen_application_cv.delay(str(application.id))
        )

        # Return immediately without waiting for AI screening.
        return Response(
            {
                "application": ApplicationSerializer(application).data,
                "screening_status": "pending",
                "message": "Application submitted. CV screening has been queued.",
            },
            status=status.HTTP_201_CREATED,
        )
