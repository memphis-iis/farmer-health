from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from assessments.models import Assessment, Survey
from progress.models import SeasonalProfile
from progress.scoring import BayesianModel

User = get_user_model()


def make_user(n=1):
    return User.objects.create_user(
        username=f"farmer{n}",
        email=f"farmer{n}@example.com",
        password="testpass123",
        phone_number=f"555555010{n}",
    )


class BayesianPosteriorTests(TestCase):
    """The math, tested directly with (completed_at, average) pairs."""

    def setUp(self):
        self.model = BayesianModel()
        self.now = timezone.now()
        # Start with no baselines, so the prior is DEFAULT_BASELINE (3.0)
        SeasonalProfile.objects.all().delete()

    def test_no_history_returns_prior(self):
        post = self.model.posterior([], as_of=self.now)
        self.assertAlmostEqual(post.mean, 3.0)
        self.assertAlmostEqual(post.variance, 1.0)

    def test_one_checkin_lands_between_baseline_and_score(self):
        post = self.model.posterior([(self.now, 2.0)], as_of=self.now)
        # prior 3.0 (weight 1) + today 2.0 (weight 2) -> 7/3
        self.assertAlmostEqual(post.mean, 7 / 3)
        self.assertTrue(2.0 < post.mean < 3.0)

    def test_more_checkins_move_toward_farmers_average(self):
        one = self.model.posterior([(self.now, 2.0)], as_of=self.now)
        five = self.model.posterior([(self.now, 2.0)] * 5, as_of=self.now)
        self.assertLess(abs(five.mean - 2.0), abs(one.mean - 2.0))

    def test_older_checkin_counts_less(self):
        recent = self.model.posterior([(self.now, 1.0)], as_of=self.now)
        old = self.model.posterior(
            [(self.now - timedelta(days=90), 1.0)], as_of=self.now
        )
        # 90 days = one half-life: weight drops from 2 to 1 -> (3 + 1) / 2
        self.assertAlmostEqual(old.mean, 2.0)
        self.assertLess(recent.mean, old.mean)

    def test_seasonal_profile_sets_prior(self):
        SeasonalProfile.objects.create(
            month=self.now.month, expected_baseline=2.0, season_label="Test"
        )
        post = self.model.posterior([], as_of=self.now)
        self.assertAlmostEqual(post.mean, 2.0)

    def test_variance_shrinks_with_more_checkins(self):
        none = self.model.posterior([], as_of=self.now)
        one = self.model.posterior([(self.now, 2.0)], as_of=self.now)
        two = self.model.posterior([(self.now, 2.0)] * 2, as_of=self.now)
        self.assertLess(one.variance, none.variance)
        self.assertLess(two.variance, one.variance)

    def test_interval_surrounds_mean(self):
        post = self.model.posterior([(self.now, 2.0)], as_of=self.now)
        low, high = post.interval
        self.assertLess(low, post.mean)
        self.assertGreater(high, post.mean)


class BayesianModelAssessmentTests(TestCase):
    """score() and weighted_history() against real Assessment rows."""

    def setUp(self):
        self.model = BayesianModel()
        self.user = make_user()
        self.survey = Survey.objects.create(title="Test Survey", version=1)
        self.now = timezone.now()
        SeasonalProfile.objects.all().delete()

    def make_assessment(self, average, days_ago, user=None):
        return Assessment.objects.create(
            user=user or self.user,
            survey=self.survey,
            completed_at=self.now - timedelta(days=days_ago),
            average_score=average,
        )

    def test_version(self):
        self.assertEqual(self.model.version, "bayesian-v1")

    def test_score_uses_posterior_mean(self):
        a = self.make_assessment(2.0, days_ago=0)
        result = self.model.score(self.user, a)
        self.assertAlmostEqual(result.average_score, 2.0)
        self.assertAlmostEqual(result.weighted_score, 7 / 3)

    def test_score_ignores_later_assessments(self):
        first = self.make_assessment(2.0, days_ago=10)
        self.make_assessment(5.0, days_ago=0)
        alone = self.model.posterior(
            [(first.completed_at, 2.0)], as_of=first.completed_at
        )
        result = self.model.score(self.user, first)
        self.assertAlmostEqual(result.weighted_score, alone.mean)

    def test_weighted_history_matches_score_at_each_point(self):
        assessments = [
            self.make_assessment(2.0, days_ago=60),
            self.make_assessment(3.5, days_ago=30),
            self.make_assessment(1.5, days_ago=0),
        ]
        history = self.model.weighted_history(self.user)
        self.assertEqual(len(history), 3)
        for a, point in zip(assessments, history):
            self.assertAlmostEqual(
                point.weighted_score, self.model.score(self.user, a).weighted_score
            )

    def test_wrong_user_raises(self):
        other = make_user(2)
        a = self.make_assessment(2.0, days_ago=0, user=other)
        with self.assertRaises(ValueError):
            self.model.score(self.user, a)

    def test_incomplete_assessment_raises(self):
        a = Assessment.objects.create(user=self.user, survey=self.survey)
        with self.assertRaises(ValueError):
            self.model.score(self.user, a)

    def test_no_responses_raises(self):
        a = Assessment.objects.create(
            user=self.user, survey=self.survey, completed_at=self.now
        )
        with self.assertRaises(ValueError):
            self.model.score(self.user, a)
