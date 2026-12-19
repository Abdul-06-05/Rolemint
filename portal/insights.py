"""Read-only dashboard aggregates and recruiter reports."""

import csv
from datetime import timedelta
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.utils import timezone
from .models import Candidate, Event, User


def overview(user, jobs, apps):
    today = timezone.localdate()
    start = today - timedelta(days=6)
    daily = dict(
        apps.order_by()
        .filter(created__date__gte=start)
        .annotate(day=TruncDate("created"))
        .values_list("day")
        .annotate(total=Count("pk"))
    )
    maximum = max(daily.values(), default=1)
    week = []
    for index in range(7):
        day = start + timedelta(days=index)
        count = daily.get(day, 0)
        week.append((day, count, round(100 * count / maximum)))
    data = dict(
        week=week,
        weekly=sum(daily.values()),
        offers=apps.filter(status="Offer").count(),
        hires=apps.filter(status="Hired").count(),
    )
    if user.candidate:
        profile = Candidate.objects.filter(user=user).first()
        fields = ["headline", "city", "skills", "bio", "resume"]
        data["missing"] = [k for k in fields if not profile or not getattr(profile, k)]
        data["completion"] = 100 - 20 * len(data["missing"])
    if user.is_staff and user.has_perm("portal.view_user"):
        data["people"] = User.objects.count()
        data["candidates"] = User.objects.filter(
            role="candidate", is_staff=False
        ).count()
        data["recruiters"] = User.objects.filter(
            role="recruiter", is_staff=False
        ).count()
    if not user.candidate:
        data["active"] = jobs.filter(
            published=True, deadline__gte=today, company__owner__is_active=True
        ).count()
        if user.can_review:
            data["activity"] = (
                Event.objects.filter(application_id__in=apps.order_by().values("pk"))
                .select_related("application__job")
                .defer("application__resume", "application__cover")[:6]
            )
    return data


def export_report(rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="rolemint-openings.csv"'
    response["Cache-Control"] = "private, no-store"
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Opening ID", "Role", "Company", "Applications", "Hired"])

    def safe(value):
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value

    for item in rows.iterator():
        writer.writerow(
            [
                item["job_id"],
                safe(item["job__title"]),
                safe(item["job__company__name"]),
                item["n"],
                item["hired"],
            ]
        )
    return response
