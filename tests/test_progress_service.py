from datetime import timedelta
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from assessments.models import Assessment, Survey, TrendDirection
from progress.scoring import ProgressPoint, ScoringModel, SimpleAverageModel
from progress.services import ProgressService

User = get_user_model()


def make_user(n=1):
    return User.objects.create_user(
        username=f"farmer{n}",
        email=f"farmer{n}@example.com",
        password="testpass123",
        phone_number=f"555555010{n}",
    )


class FixedScoreModel(ScoringModel):
    """Stand-in model that always reports a weighted score of 4.2."""

    version = "fixed-test"

    def score(self, user, assessment):
        raise NotImplementedError

    def weighted_history(self, user):
        return [
            ProgressPoint(
                date=timezone.now().date(),
                average_score=1.0,
                weighted_score=4.2,
                tier="",
            )
        ]


class ProgressServiceModelTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.survey = Survey.objects.create(title="Test Survey", version=1)
        self.now = timezone.now()
        self.service = ProgressService()

    def make_assessment(self, average, days_ago, **extra):
        return Assessment.objects.create(
            user=self.user,
            survey=self.survey,
            completed_at=self.now - timedelta(days=days_ago),
            average_score=average,
            **extra,
        )

    def test_default_model_is_simple_average(self):
        self.assertIsInstance(self.service.model, SimpleAverageModel)

    def test_history_average_matches_each_assessment(self):
        self.make_assessment(2.0, days_ago=10)
        self.make_assessment(3.0, days_ago=0)
        averages = [p.average_score for p in self.service.weighted_trend(self.user)]
        self.assertEqual(averages, [2.0, 3.0])

    def test_weighted_score_shown_after_one_checkin(self):
        self.make_assessment(2.6, days_ago=0)
        self.assertAlmostEqual(self.service.current_weighted_score(self.user), 2.6)

    def test_stored_weighted_score_is_ignored(self):
        self.make_assessment(2.0, days_ago=0, weighted_score=4.9)
        self.assertAlmostEqual(self.service.current_weighted_score(self.user), 2.0)

    def test_nothing_without_assessments(self):
        self.assertEqual(self.service.weighted_trend(self.user), [])
        self.assertIsNone(self.service.current_weighted_score(self.user))
        self.assertIsNone(self.service.trend_direction(self.user))

    def test_different_model_changes_output(self):
        self.make_assessment(2.0, days_ago=0)
        service = ProgressService(model=FixedScoreModel())
        self.assertAlmostEqual(service.current_weighted_score(self.user), 4.2)

    def test_trend_direction_stable_after_one_checkin(self):
        self.make_assessment(2.0, days_ago=0)
        self.assertEqual(self.service.trend_direction(self.user), TrendDirection.STABLE)

    def test_trend_direction_worsening(self):
        self.make_assessment(2.0, days_ago=10)
        self.make_assessment(3.0, days_ago=0)
        self.assertEqual(
            self.service.trend_direction(self.user), TrendDirection.WORSENING
        )

    def test_trend_direction_improving(self):
        self.make_assessment(3.0, days_ago=10)
        self.make_assessment(2.0, days_ago=0)
        self.assertEqual(
            self.service.trend_direction(self.user), TrendDirection.IMPROVING
        )

    def test_trend_direction_skips_assessment_without_average(self):
        self.make_assessment(2.0, days_ago=10)
        self.make_assessment(3.0, days_ago=5)
        # Completed but no responses: scoring it would raise ValueError
        self.make_assessment(None, days_ago=0)
        self.assertEqual(
            self.service.trend_direction(self.user), TrendDirection.WORSENING
        )

    def test_dashboard_history_shows_weighted_scores(self):
        self.make_assessment(2.6, days_ago=1)
        self.make_assessment(3.6, days_ago=0)
        self.client.force_login(self.user)
        response = self.client.get(reverse("progress:dashboard"))
        self.assertEqual(response.status_code, 200)
        weighted = [p.weighted_score for p in response.context["history"]]
        self.assertEqual([round(w, 2) for w in weighted], [3.1, 2.6])