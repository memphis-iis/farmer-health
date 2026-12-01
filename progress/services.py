
from statistics import mean

from django.utils import timezone
from .scoring import ProgressPoint, SimpleAverageModel

def __init__(self, repository=None, model=None):
    self.repository = repository
    self.model = model or SimpleAverageModel()




class ProgressService:
    def __init__(self, repository=None, model=None):
        self.repository = repository
        self.model = model or SimpleAverageModel()

    def _history(self, user):
        if self.repository is not None:
            rows = self.repository.get_history(user)
        else:
                rows = user.assessments.all()
        return sorted(
                (a for a in rows if a.completed_at),
                key=lambda a: a.completed_at,
            )

    def weighted_trend(self, user) -> list[ProgressPoint]:
        return self.model.weighted_history(user)

    def current_weighted_score(self, user) -> float | None:
        trend = self.weighted_trend(user)
        return trend[-1].weighted_score if trend else None

    def trend_direction(self, user):
        scored = [
            assessment for assessment in self._history(user)
            if assessment.average_score is not None
        ]

        if not scored:
            return None
        latest = scored[-1]
        result = self.model.score(user, latest)
        return result.trend_direction
        
    def assessements_in_month(self, user, year: int, month: int) -> list:
        return [
                a for a in self._history(user)
                if timezone.localtime(a.completed_at).year == year
                and timezone.localtime(a.completed_at).month == month
            ]

    def monthly_average(self, user, year: int, month: int) -> float | None:
            scores = [
                a.average_score
                for a in self.assessements_in_month(user, year, month)
                if a.average_score is not None
            ]
            return mean(scores) if scores else None