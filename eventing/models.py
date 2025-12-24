from django.db import models


class AuditLog(models.Model):
    event_name = models.CharField(max_length=64)
    payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.event_name} at {self.created_at}"
