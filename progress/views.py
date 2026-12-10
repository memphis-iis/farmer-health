from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.shortcuts import render

from assessments.models import Assessment
from progress.services import ProgressService

def score_icon(score):
    """Map an average score (1-5, lower is better) to one of three icons."""
    if score is None:
        return {"icon": "➖", "label": "No data yet", "css_class": "", "is_symbol": False}
    if score <= 2.5:
        return {"icon": "heart_plus", "label": "Doing well", "css_class": "icon-good", "is_symbol": True}
    if score <= 3.5:
        return {"icon": "sunny", "label": "Fair", "css_class": "icon-fair", "is_symbol": True}
    return {"icon": "wheat", "label": "Struggling", "css_class": "icon-poor", "is_symbol": True}

@login_required
def dashboard(request):
    # Retrieve only this user's completed assessments.
    assessments = Assessment.objects.filter(
        user=request.user,
        completed_at__isnull=False,
    ).order_by("-completed_at")

    latest_assessment = assessments.first()

    # Calculate the average of saved assessment averages.
    average_score = assessments.aggregate(
        average=Avg("average_score")
    )["average"]

    # Reuse the existing ProgressService.
    service = ProgressService()
    # Newest first for the table; same source as the weighted score card
    history = list(reversed(service.weighted_trend(request.user)))
    current_weighted_score = service.current_weighted_score(request.user)
    trend_direction = service.trend_direction(request.user)

    trend_labels = {
        "IMPROVING": "Improving",
        "STABLE": "Stable",
        "DECLINED": "Declining",
        "WORSENING": "Worsening",
    }

    # Prepare the 10 most recent assessments for the chart.
    chart_assessments = list(assessments[:10])
    chart_assessments.reverse()

    chart_data = []

    for assessment in chart_assessments:
        score = assessment.average_score

        if score is not None:
            chart_data.append({
                "score": score,
                "label": assessment.completed_at.strftime("%b %d"),
                "height": max(5, min(160, score * 32)),
            })

    context = {
        "assessments": assessments,
        "latest_assessment": latest_assessment,
        "average_score": average_score,
        "average_score_icon": score_icon(average_score),
        "current_weighted_score": current_weighted_score,
        "history": history,
        "wellbeing_tier": (
            latest_assessment.get_tier_display()
            if latest_assessment else None
        ),
        "trend_direction": trend_labels.get(
            trend_direction, "Not available"
        ),
        "has_assessments": assessments.exists(),
        "chart_data": chart_data,
    }

    return render(request, "progress/dashboard.html", context)
