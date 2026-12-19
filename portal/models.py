from django.contrib.auth.models import AbstractUser
from django.db import models as m
from django.utils import timezone


class User(AbstractUser):
    email = m.EmailField(unique=True)
    role = m.CharField(
        max_length=12,
        choices=[("candidate", "Candidate"), ("recruiter", "Recruiter")],
        default="candidate",
    )

    def clean(self):
        super().clean()
        self.email = self.email.lower()

    @property
    def candidate(self):
        return not self.is_staff and self.role == "candidate"

    @property
    def recruiter(self):
        return not self.is_staff and self.role == "recruiter"

    @property
    def can_review(self):
        return (
            not self.is_staff
            or self.has_perm("portal.view_application")
            or self.has_perm("portal.change_application")
        )

    @property
    def can_decide(self):
        return self.recruiter or (
            self.is_staff and self.has_perm("portal.change_application")
        )

    def __str__(self):
        return self.get_full_name() or self.username


class Candidate(m.Model):
    user = m.OneToOneField(User, on_delete=m.CASCADE, related_name="profile")
    headline = m.CharField(max_length=120, blank=True)
    city = m.CharField(max_length=90, blank=True)
    skills = m.CharField(max_length=400, blank=True)
    bio = m.TextField(max_length=2000, blank=True)
    resume = m.BinaryField(null=True)

    def __str__(self):
        return str(self.user)


class Company(m.Model):
    owner = m.OneToOneField(User, on_delete=m.CASCADE)
    name = m.CharField(max_length=110)
    city = m.CharField(max_length=90)
    website = m.URLField(blank=True)
    about = m.TextField(max_length=4000)

    def __str__(self):
        return self.name


class Job(m.Model):
    company = m.ForeignKey(Company, on_delete=m.CASCADE, related_name="jobs")
    title = m.CharField(max_length=130)
    city = m.CharField(max_length=90)
    mode = m.CharField(
        max_length=12, choices=[(x, x) for x in ("Remote", "Hybrid", "On-site")]
    )
    kind = m.CharField(
        "Employment type",
        max_length=15,
        choices=[(x, x) for x in ("Full-time", "Part-time", "Internship", "Contract")],
    )
    salary = m.PositiveIntegerField("Annual pay (INR)", null=True, blank=True)
    description = m.TextField(max_length=8000)
    skills = m.CharField("Required skills", max_length=400)
    deadline = m.DateField()
    published = m.BooleanField(default=True)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created", "-pk"]
        indexes = [m.Index(fields=["published", "deadline"])]

    @property
    def available(self):
        return (
            self.published
            and self.deadline >= timezone.localdate()
            and self.company.owner.is_active
        )

    def __str__(self):
        return self.title


class Saved(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    job = m.ForeignKey(Job, on_delete=m.CASCADE)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "job")


class Application(m.Model):
    stages = [
        "Submitted",
        "Reviewing",
        "Interview",
        "Offer",
        "Hired",
        "Rejected",
        "Withdrawn",
    ]
    job = m.ForeignKey(Job, on_delete=m.PROTECT, related_name="applications")
    candidate = m.ForeignKey(User, on_delete=m.CASCADE, related_name="applications")
    cover = m.TextField("Cover letter", max_length=4000, blank=True)
    resume = m.BinaryField()
    status = m.CharField(
        max_length=16, choices=[(s, s) for s in stages], default="Submitted"
    )
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]
        unique_together = ("candidate", "job")
        constraints = [
            m.CheckConstraint(
                condition=m.Q(
                    status__in=[
                        "Submitted",
                        "Reviewing",
                        "Interview",
                        "Offer",
                        "Hired",
                        "Rejected",
                        "Withdrawn",
                    ]
                ),
                name="valid_application_stage",
            )
        ]

    def __str__(self):
        return f"{self.candidate} · {self.job}"


class Event(m.Model):
    application = m.ForeignKey(Application, on_delete=m.CASCADE, related_name="events")
    stage = m.CharField(max_length=16)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created", "-pk"]


class Notice(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    message = m.CharField(max_length=500)
    application = m.ForeignKey(Application, null=True, on_delete=m.SET_NULL)
    seen = m.BooleanField(default=False)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created", "-pk"]
