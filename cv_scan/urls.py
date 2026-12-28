#cv_scan/urls.py
from django.urls import path
from .views import JobListCreateView, JobDetailView, ApplicationListCreateView

urlpatterns = [
    path("jobs/", JobListCreateView.as_view(), name="job-list"),
    path("jobs/<uuid:pk>/", JobDetailView.as_view(), name="job-detail"),
    path("applications/", ApplicationListCreateView.as_view(), name="application-list-create"),
]