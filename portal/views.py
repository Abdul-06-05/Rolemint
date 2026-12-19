from functools import wraps
from .insights import overview, export_report
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction, IntegrityError
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404 as get, render, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from io import BytesIO
from .models import Application, Candidate, Company, Event, Job, Notice, Saved, User
from .forms import (
    AccountForm,
    ApplyForm,
    CompanyForm,
    Filters,
    JobForm,
    ProfileForm,
    Register,
)


def role(name):
    def decorate(view):
        @login_required
        @wraps(view)
        def guarded(request, *args, **kwargs):
            if not getattr(request.user, name):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return guarded

    return decorate


def inbox_count(request):
    return (
        {"unread": Notice.objects.filter(user=request.user, seen=False).count()}
        if request.user.is_authenticated
        else {}
    )


def page(request, items):
    return Paginator(items, 12).get_page(request.GET.get("page"))


def editor(request, form, title, action, **kw):
    return render(
        request, "form.html", dict(form=form, title=title, action=action, **kw)
    )


def live():
    return Job.objects.select_related("company__owner").filter(
        published=True,
        deadline__gte=timezone.localdate(),
        company__owner__is_active=True,
    )


def saved_ids(user):
    return (
        Saved.objects.filter(user=user).values_list("job_id", flat=True)
        if user.is_authenticated and user.candidate
        else []
    )


def home(request):
    return render(
        request,
        "home.html",
        dict(jobs=live()[:6], filters=Filters(), saved=saved_ids(request.user)),
    )


def listings(request):
    jobs = live()
    filters = Filters(request.GET)
    if filters.is_valid():
        d = filters.cleaned_data
        if q := d["q"]:
            jobs = jobs.filter(
                Q(title__icontains=q)
                | Q(skills__icontains=q)
                | Q(company__name__icontains=q)
            )
        if d["city"]:
            jobs = jobs.filter(city__icontains=d["city"])
        for f in ["mode", "kind"]:
            if d[f]:
                jobs = jobs.filter(**{f: d[f]})
        if d["minimum"]:
            jobs = jobs.filter(salary__gte=d["minimum"])
    else:
        jobs = jobs.none()
    results = page(request, jobs)
    return render(
        request,
        "jobs.html",
        dict(
            jobs=results,
            results=results,
            filters=filters,
            saved=saved_ids(request.user),
        ),
    )


def company(request, pk):
    c = get(Company, pk=pk, owner__is_active=True)
    return render(
        request,
        "company.html",
        dict(company=c, jobs=live().filter(company=c), saved=saved_ids(request.user)),
    )


def detail(request, pk):
    job = get(Job, pk=pk)
    u = request.user
    app = None
    if u.is_authenticated and u.candidate:
        app = u.applications.filter(job=job).defer("resume").first()
    if not job.available and not (
        (
            u.is_staff
            and (
                u.has_perm("portal.view_job")
                or (u.can_review and job.applications.exists())
            )
        )
        or job.company.owner_id == u.pk
        or app
        or pk in saved_ids(u)
    ):
        raise Http404
    return render(
        request, "detail.html", dict(job=job, application=app, saved=saved_ids(u))
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = Register(
        request.POST if request.method == "POST" else None,
        initial={
            "role": (
                "recruiter" if request.GET.get("role") == "recruiter" else "candidate"
            )
        },
    )
    if form.is_valid():
        try:
            with transaction.atomic():
                u = form.save()
                if u.candidate:
                    Candidate.objects.create(user=u)
        except IntegrityError:
            form.add_error(None, "Username or email already in use.")
        else:
            login(request, u)
            return redirect("profile")
    return editor(request, form, "Create your account", "Register")


@login_required
def account(request):
    form = AccountForm(
        request.POST if request.method == "POST" else None, instance=request.user
    )
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("email", "This email is already registered.")
            return editor(request, form, "Account details", "Save changes")
        messages.success(request, "Account updated.")
        return redirect("dashboard")
    return editor(request, form, "Account details", "Save changes")


@login_required
def profile(request):
    u = request.user
    if u.is_staff:
        return redirect("/admin/")
    instance = (
        Company.objects.filter(owner=u).first() or Company(owner=u)
        if u.recruiter
        else Candidate.objects.get_or_create(user=u)[0]
    )
    form = (CompanyForm if u.recruiter else ProfileForm)(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=instance,
    )
    if form.is_valid():
        if u.candidate:
            d = form.cleaned_data
            if d["remove"]:
                instance.resume = None
            elif d["upload"]:
                instance.resume = d["upload"]
        form.save()
        messages.success(request, "Profile saved.")
        return redirect("dashboard")
    return editor(
        request,
        form,
        "Company profile" if u.recruiter else "Candidate profile",
        "Save profile",
        profile=instance,
    )


def scoped(u):
    jobs = Job.objects.select_related("company__owner")
    apps = Application.objects.select_related("job__company", "candidate").defer(
        "resume"
    )
    if u.recruiter:
        return jobs.filter(company__owner=u), apps.filter(job__company__owner=u)
    if u.candidate:
        return jobs.filter(saved__user=u), apps.filter(candidate=u)
    if not u.is_staff:
        raise PermissionDenied
    if not u.has_perm("portal.view_job"):
        jobs = jobs.none()
    if not u.can_review:
        apps = apps.none()
    return jobs, apps


@login_required
def dashboard(request):
    u = request.user
    jobs, apps = scoped(u)
    return render(
        request,
        "dashboard.html",
        dict(
            jobs=jobs[:6],
            apps=apps[:5],
            total=apps.count(),
            job_count=jobs.count(),
            **overview(u, jobs, apps),
            interviews=apps.filter(status="Interview").count(),
            saved=saved_ids(u),
        ),
    )


@role("recruiter")
def manage(request):
    # Keep grouping away from Oracle NCLOB job descriptions.
    from django.db.models import OuterRef, Subquery
    from django.db.models.functions import Coalesce

    totals = (
        Application.objects.filter(job_id=OuterRef("pk"))
        .order_by()
        .values("job_id")
        .annotate(n=Count("pk"))
        .values("n")
    )
    results = page(
        request,
        scoped(request.user)[0]
        .annotate(applicant_count=Coalesce(Subquery(totals), 0))
        .order_by("-created", "-pk"),
    )
    return render(request, "manage.html", dict(jobs=results, results=results))


@role("recruiter")
def job_edit(request, pk=None):
    c = Company.objects.filter(owner=request.user).first()
    if not c:
        messages.info(request, "Create your company profile before posting a job.")
        return redirect("profile")
    job = get(Job, company=c, pk=pk) if pk else Job(company=c)
    form = JobForm(request.POST if request.method == "POST" else None, instance=job)
    if form.is_valid():
        form.save()
        messages.success(request, "Job saved.")
        return redirect("manage")
    return editor(request, form, "Edit job" if pk else "Post a job", "Save job")


@role("recruiter")
@require_POST
@transaction.atomic
def job_delete(request, pk):
    job = get(Job.objects.select_for_update(), pk=pk, company__owner=request.user)
    if job.applications.exists():
        messages.error(
            request,
            "This job has applications. Uncheck Published when editing to close it and preserve records.",
        )
    else:
        job.delete()
        messages.success(request, "Job deleted.")
    return redirect("manage")


@role("candidate")
def saved(request):
    results = page(request, scoped(request.user)[0].order_by("-saved__created"))
    return render(
        request,
        "jobs.html",
        dict(results=results, jobs=results, saved=saved_ids(request.user)),
    )


@role("candidate")
@require_POST
def bookmark(request, pk):
    if request.POST.get("remove"):
        Saved.objects.filter(user=request.user, job_id=pk).delete()
    else:
        Saved.objects.get_or_create(user=request.user, job=get(live(), pk=pk))
    messages.success(
        request,
        "Removed from saved jobs." if request.POST.get("remove") else "Job saved.",
    )
    return redirect("saved")


def record(app, recipient):
    Event.objects.create(application=app, stage=app.status)
    Notice.objects.create(
        user=recipient,
        message=f"{app.job} · {app.candidate.username} · {app.status}",
        application=app,
    )


@role("candidate")
@transaction.atomic
def apply(request, pk):
    job = get(
        Job.objects.select_for_update() if request.method == "POST" else Job, pk=pk
    )
    u = request.user
    existing = u.applications.filter(job=job).only("pk").first()
    if existing:
        return redirect("application", existing.pk)
    if not job.available:
        raise Http404
    profile = Candidate.objects.get_or_create(user=u)[0]
    form = ApplyForm(
        request.POST if request.method == "POST" else None, request.FILES or None
    )
    if form.is_valid():
        resume = form.cleaned_data["upload"] or profile.resume
        if not resume:
            form.add_error("upload", "Please attach a résumé.")
        else:
            app = Application.objects.create(
                candidate=u, job=job, resume=resume, cover=form.cleaned_data["cover"]
            )
            record(app, job.company.owner)
            return redirect("application", app.pk)
    return editor(
        request,
        form,
        f"Apply for {job} at {job.company}",
        "Submit application",
        profile=profile,
    )


@login_required
def applications(request):
    jobs, apps = scoped(request.user)
    if not request.user.can_review:
        raise PermissionDenied
    query = request.GET.get("q", "").strip()[:120]
    if query:
        match = Q(job__title__icontains=query) | Q(job__company__name__icontains=query)
        if not request.user.candidate:
            match |= (
                Q(candidate__username__icontains=query)
                | Q(candidate__first_name__icontains=query)
                | Q(candidate__last_name__icontains=query)
            )
        apps = apps.filter(match)
    selected = request.GET.get("job", "")
    if selected.isdecimal() and len(selected) < 19:
        apps = apps.filter(job_id=int(selected))
    status = request.GET.get("status")
    if status in Application.stages:
        apps = apps.filter(status=status)
    results = page(request, apps.order_by("-created", "-pk"))
    board = None
    if request.GET.get("view") == "board":
        board = [
            (stage, [a for a in results if a.status == stage])
            for stage in Application.stages
            if not status or status not in Application.stages or stage == status
        ]
    return render(
        request,
        "applications.html",
        dict(
            apps=results,
            results=results,
            jobs=jobs,
            stages=Application.stages,
            board=board,
        ),
    )


def options(app):
    if app.status in ["Hired", "Rejected", "Withdrawn"]:
        return []
    return [x for x in Application.stages[1:-1] if x != app.status]


@login_required
def application(request, pk):
    app = get(scoped(request.user)[1], pk=pk)
    return render(request, "application.html", dict(app=app, options=options(app)))


@login_required
@require_POST
@transaction.atomic
def change(request, pk):
    u = request.user
    if not (u.candidate or u.can_decide):
        raise PermissionDenied
    app = get(scoped(u)[1].select_for_update(), pk=pk)
    stage = request.POST.get("status")
    if not options(app) or stage not in (
        ["Withdrawn"] if u.candidate else options(app)
    ):
        raise PermissionDenied
    if request.POST.get("previous", app.status) != app.status:
        messages.warning(
            request,
            "The application has changed. Check the latest stage before updating.",
        )
        return redirect("application", pk)
    app.status = stage
    app.save(update_fields=["status"])
    record(app, app.job.company.owner if u.candidate else app.candidate)
    messages.success(request, "Application moved to " + stage + ".")
    return redirect("application", pk)


@login_required
@never_cache
def download(request, pk=None):
    if pk:
        data = get(scoped(request.user)[1].defer(None), pk=pk).resume
    elif request.user.candidate:
        data = get(Candidate, user=request.user).resume
    else:
        raise PermissionDenied
    if not data:
        raise Http404
    return FileResponse(
        BytesIO(data),
        as_attachment=True,
        filename="resume.pdf",
        content_type="application/pdf",
    )


@login_required
def notices(request):
    items = Notice.objects.filter(user=request.user)
    if request.method == "POST":
        items.update(seen=True)
        return redirect("notices")
    return render(request, "notices.html", dict(results=page(request, items)))


@login_required
def reports(request):
    jobs, apps = scoped(request.user)
    if not request.user.can_review:
        raise PermissionDenied
    counts = dict(apps.order_by().values_list("status").annotate(n=Count("id")))
    total = sum(counts.values())
    rows = [
        (s, counts.get(s, 0), round(100 * counts.get(s, 0) / (total or 1)))
        for s in Application.stages
    ]
    by_job = (
        apps.order_by()
        .values("job_id", "job__title", "job__company__name")
        .annotate(n=Count("id"), hired=Count("id", filter=Q(status="Hired")))
        .order_by("-n", "job_id")
    )
    if request.GET.get("format") == "csv":
        return export_report(by_job)
    return render(
        request,
        "reports.html",
        dict(rows=rows, total=total, results=page(request, by_job)),
    )
