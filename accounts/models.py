#accounts/models.py/userprofile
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

    branch = models.ForeignKey(
        "org_tenant.Branch",
        on_delete=models.PROTECT,
        related_name="user_profiles",
    )