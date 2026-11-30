from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from notification.models import Notification

User = get_user_model()


def make_user(n=1):
    return User.objects.create_user(
        username=f"farmer{n}",
        email=f"farmer{n}@example.com",
        password="testpass123",
        phone_number=f"555555010{n}",
    )


class NotificationModelTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def make_notification(self, **kwargs):
        fields = {
            "user": self.user,
            "channel": User.NotifyChannel.EMAIL,
            "message": "Time for your check-in.",
        }
        fields.update(kwargs)
        return Notification.objects.create(**fields)

    def test_defaults_to_reminder_and_pending(self):
        n = self.make_notification()
        self.assertEqual(n.type, Notification.Type.REMINDER)
        self.assertEqual(n.status, Notification.Status.PENDING)

    def test_created_at_set_and_sent_at_empty(self):
        n = self.make_notification()
        self.assertIsNotNone(n.created_at)
        self.assertIsNone(n.sent_at)

    def test_reachable_from_user(self):
        n = self.make_notification()
        self.assertEqual(list(self.user.notifications.all()), [n])

    def test_newest_first(self):
        older = self.make_notification()
        Notification.objects.filter(pk=older.pk).update(
            created_at=timezone.now() - timedelta(days=1)
        )
        newer = self.make_notification()
        self.assertEqual(list(Notification.objects.all()), [newer, older])

    def test_str(self):
        n = Notification.objects.get(pk=self.make_notification().pk)
        self.assertEqual(str(n), f"REMINDER {self.user} (PENDING)")

    def test_deleted_with_user(self):
        self.make_notification()
        self.user.delete()
        self.assertEqual(Notification.objects.count(), 0)

    def test_rejects_unknown_channel(self):
        n = Notification(user=self.user, channel="PIGEON", message="hi")
        with self.assertRaises(ValidationError):
            n.full_clean()

    def test_requires_channel(self):
        n = Notification(user=self.user, message="hi")
        with self.assertRaises(ValidationError):
            n.full_clean()
