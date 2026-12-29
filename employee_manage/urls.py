# employee_manage/urls.py
from rest_framework.routers import DefaultRouter

from .views import (
    DepartmentViewSet,
    DesignationViewSet,
    EmployeeViewSet,
    EmployeeContactViewSet,
    EmployeeDocumentViewSet,
    EmploymentHistoryViewSet,
)

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("designations", DesignationViewSet, basename="designation")
router.register("employees", EmployeeViewSet, basename="employee")
router.register("employee-contacts", EmployeeContactViewSet, basename="employee-contact")
router.register("employee-documents", EmployeeDocumentViewSet, basename="employee-document")
router.register("employment-history", EmploymentHistoryViewSet, basename="employment-history")

urlpatterns = router.urls