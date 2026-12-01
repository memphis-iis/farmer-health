import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from assessments.models import TrendDirection
from resources.models import Tier
from .models import SeasonalProfile

@dataclass(frozen=True)
class ScoreResult:
    average_score: float
    tier: Tier
    weighted_score: float
    trend_direction: TrendDirection


@dataclass(frozen=True)
class ProgressPoint:
    date: date
    average_score: float
    weighted_score: float
    tier: Tier


class ScoringModel(ABC):
    """Contract every scoring model follows. Does no math itself."""

    version = "base"

    @abstractmethod
    def score(self, user, assessment):
        """Return a ScoreResult for this assessment, in light of the user's history.
        Does not save anything; the caller writes the result onto the Assessment."""

    @abstractmethod
    def weighted_history(self, user):
        """Return one ProgressPoint per completed assessment, oldest first."""

class SimpleAverageModel(ScoringModel):
    version = "simple-average-v1"
    STABLE_THRESHOLD = 0.1

    def score(self, user, assessment):
        if assessment.user_id != user.id:
            raise ValueError("Assessment does not belong to this user")

        if assessment.completed_at is None:
            raise ValueError("Cannot score an assessment that isn't completed")

        today = self._average_of(assessment)
        if today is None:
            raise ValueError("Assessment has no responses to average")

        earlier = self._completed(user).filter(completed_at__lt=assessment.completed_at)

        averages = [a.average_score for a in earlier]
        averages.append(today)


        return ScoreResult(
            average_score=today,
            tier=assessment.tier,
            weighted_score=self._mean(averages),
            trend_direction=self._trend(averages),
        )

    def weighted_history(self, user):
        points =[]
        running = []

        for a in self._completed(user):
            running.append(a.average_score)
            points.append(
                ProgressPoint(
                    date=a.completed_at.date(),
                    average_score=a.average_score,
                    weighted_score=self._mean(running),
                    tier=a.tier
                )
            )
        return points

    def _completed(self, user):
        # Completed and already averaged; a None average would break the math
        return user.assessments.filter(
            completed_at__isnull=False,
            average_score__isnull=False,
        ).order_by("completed_at")

    @staticmethod
    def _average_of(assessment):
        # Prefer the stored value; fall back to computing it from responses
        if assessment.average_score is not None:
            return assessment.average_score
        return assessment.calculate_average()

    @staticmethod
    def _mean(values):
        return sum(values) / len(values) if values else 0.0

    def _trend(self, averages):
        if len(averages) < 2:
            return TrendDirection.STABLE  # first assessment: nothing to compare

        diff = averages[-1] - self._mean(averages[:-1])
        if diff > self.STABLE_THRESHOLD:
            # Higher score = more stress = wellbeing worsened 
            return TrendDirection.WORSENING
        if diff < -self.STABLE_THRESHOLD:
            return TrendDirection.IMPROVING
        return TrendDirection.STABLE

@dataclass(frozen=True)
class Posterior:
    mean: float
    variance: float

    @property
    def interval(self):
        # ~95% credible interval around the estimate
        half = 1.96 * math.sqrt(self.variance)
        return (self.mean - half, self.mean + half)


class BayesianModel(SimpleAverageModel):
    version = "bayesian-v1"

    DEFAULT_BASELINE = 3.0      # scale midpoint, used when no SeasonalProfile exists
    PRIOR_VARIANCE = 1.0        # how unsure we are about the baseline
    OBSERVATION_VARIANCE = 0.5  # how noisy a single check-in is
    HALF_LIFE_DAYS = 90         # an assessment's weight halves every 90 days

    def score(self, user, assessment):
        today = self._checked_average(user, assessment)
        earlier = self._completed(user).filter(completed_at__lt=assessment.completed_at)

        observations = [(a.completed_at, a.average_score) for a in earlier]
        observations.append((assessment.completed_at, today))
        post = self.posterior(observations, as_of=assessment.completed_at)

        return ScoreResult(
            average_score=today,
            tier=assessment.tier,
            weighted_score=post.mean,
            trend_direction=self._trend([value for _, value in observations]),
        )

    def weighted_history(self, user):
        points = []
        observations = []

        for a in self._completed(user):
            observations.append((a.completed_at, a.average_score))
            post = self.posterior(observations, as_of=a.completed_at)
            points.append(
                ProgressPoint(
                    date=a.completed_at.date(),
                    average_score=a.average_score,
                    weighted_score=post.mean,
                    tier=a.tier,
                )
            )
        return points

    def posterior(self, observations, as_of):
        prior_mean = self._baseline(as_of.month)
        precision = 1 / self.PRIOR_VARIANCE
        weighted_sum = prior_mean * precision

        for completed_at, value in observations:
            age_days = max((as_of - completed_at).total_seconds() / 86400, 0)
            variance = self.OBSERVATION_VARIANCE * 2 ** (age_days / self.HALF_LIFE_DAYS)
            precision += 1 / variance
            weighted_sum += value / variance

        return Posterior(mean=weighted_sum / precision, variance=1 / precision)

    def _baseline(self, month):
        profile = SeasonalProfile.objects.filter(month=month).first()
        return profile.expected_baseline if profile else self.DEFAULT_BASELINE

    def _checked_average(self, user, assessment):
        if assessment.user_id != user.id:
            raise ValueError("Assessment does not belong to this user")
        if assessment.completed_at is None:
            raise ValueError("Cannot score an assessment that isn't completed")
        today = self._average_of(assessment)
        if today is None:
            raise ValueError("Assessment has no responses to average")
        return today       