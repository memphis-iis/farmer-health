from django.db import models
from django.conf import settings
from accounts.models import User

# Create your models here.
class Notification(models.Model):

    class Type(models.TextChoices):
        REMINDER = "REMINDER", "Reminder"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    type = models.CharField(max_length=8, choices=Type.choices, default=Type.REMINDER)
    channel = models.CharField(max_length=5, choices=User.NotifyChannel.choices)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=7, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
         return f"{self.type} {self.user} ({self.status})"