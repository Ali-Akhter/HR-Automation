#accounts/models.py
import uuid

from django.conf import settings
from django.db import models

class UserProfile(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    tenant = models.ForeignKey(
        "org_tenant.Tenant",
        on_delete=models.PROTECT,
        related_name="user_profiles",
    )

    company = models.ForeignKey(
        "org_tenant.Company",
        on_delete=models.PROTECT,
        related_name="user_profiles",
    )

    branch = models.ForeignKey(
        "org_tenant.Branch",
        on_delete=models.PROTECT,
        related_name="user_profiles",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.branch.name}"