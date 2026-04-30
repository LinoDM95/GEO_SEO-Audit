from django.db import models

from apps.core.models import TimeStampedModel


class Project(TimeStampedModel):
    """A website that is scanned. For the MVP a project is implicitly created
    on the first free scan; user/organization linking comes later."""

    name = models.CharField(max_length=255)
    domain = models.CharField(max_length=512, db_index=True)
    normalized_domain = models.CharField(max_length=512, db_index=True)
    target_country = models.CharField(max_length=8, blank=True, default="")
    target_language = models.CharField(max_length=8, blank=True, default="")
    industry = models.CharField(max_length=128, blank=True, default="")

    contact_email = models.EmailField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.normalized_domain})"
