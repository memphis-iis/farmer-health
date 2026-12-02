from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from assessments.models import Assessment, Survey, TrendDirection
from resources.models import Resource, ResourceService, Tier


class ResourceServiceTest(TestCase):
    def setUp(self):
        User = get_user_model()

        # Adjust these fields to match how your project creates users.
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword",
        )

        self.survey = Survey.objects.create(
            title="Test Survey",
            question_count=1,
            scale_min=1,
            scale_max=5,
        )

    def create_assessment(self, *, completed_at, tier):
        return Assessment.objects.create(
            user=self.user,
            survey=self.survey,
            completed_at=completed_at,
            tier=tier,
            trend_direction=TrendDirection.STABLE,
        )

    def test_recommend_returns_resources_matching_latest_assessment_tier(self):
        now = timezone.now()

        self.create_assessment(
            completed_at=now - timedelta(days=2),
            tier=Tier.GREEN,
        )
        self.create_assessment(
            completed_at=now - timedelta(days=1),
            tier=Tier.YELLOW,
        )

        yellow_resource = Resource.objects.create(
            name="Yellow resource",
            tier=Tier.YELLOW,
            category="Support",
            is_national=True,
        )
        Resource.objects.create(
            name="Green resource",
            tier=Tier.GREEN,
            category="Support",
            is_national=True,
        )

        results = ResourceService.recommend(self.user)

        self.assertQuerySetEqual(results, [yellow_resource])

    def test_recommend_ignores_incomplete_assessments(self):
        now = timezone.now()

        self.create_assessment(
            completed_at=now - timedelta(days=1),
            tier=Tier.GREEN,
        )
        self.create_assessment(
            completed_at=None,
            tier=Tier.RED,
        )

        green_resource = Resource.objects.create(
            name="Green resource",
            tier=Tier.GREEN,
            category="Support",
            is_national=True,
        )
        Resource.objects.create(
            name="Red resource",
            tier=Tier.RED,
            category="Support",
            is_national=True,
        )

        results = ResourceService.recommend(self.user)

        self.assertQuerySetEqual(results, [green_resource])

    def test_recommend_returns_empty_queryset_when_user_has_no_completed_assessment(self):
        results = ResourceService.recommend(self.user)

        self.assertFalse(results.exists())

    def test_recommend_returns_empty_queryset_when_no_resources_match_tier(self):
        self.create_assessment(
            completed_at=timezone.now(),
            tier=Tier.RED,
        )
        Resource.objects.create(
            name="Green resource",
            tier=Tier.GREEN,
            category="Support",
            is_national=True,
        )

        results = ResourceService.recommend(self.user)

        self.assertFalse(results.exists())