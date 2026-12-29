
from django.contrib import admin

from .models import Tenant, Company, Branch


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "status", "contact_email")
    list_filter = ("status",)
    search_fields = ("name", "code", "contact_email")


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "status")
    list_filter = ("status", "tenant")
    search_fields = ("name", "legal_name", "registration_number")


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "company", "status")
    list_filter = ("status", "company")
    search_fields = ("name", "code")
