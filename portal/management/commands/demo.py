from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from portal.models import Company, User, Job


class Command(BaseCommand):
    help = "Create fictional employers and six open jobs. Demo accounts cannot sign in until assigned passwords."

    @transaction.atomic
    def handle(self, **options):
        companies = [
            (
                "Fern Works",
                "Pune",
                "We build inventory tools for local retailers.",
                "Django Developer",
                "Hybrid",
                950000,
                "Python, Django, Oracle SQL",
                "Build order APIs, tune database queries and write integration tests for the fulfilment team.",
            ),
            (
                "Orbit Studio",
                "Bengaluru",
                "Our design team builds accessible educational products.",
                "Product Designer",
                "Remote",
                1200000,
                "Figma, Prototyping, Accessibility",
                "Interview teachers, prototype new lessons and maintain our component library.",
            ),
            (
                "Kite Labs",
                "Hyderabad",
                "We develop reporting software for logistics teams.",
                "Data Analyst",
                "On-site",
                800000,
                "SQL, Excel, Python",
                "Investigate delivery delays and design weekly dashboards with operations leads.",
            ),
            (
                "Cedar Systems",
                "Chennai",
                "We help small businesses manage their accounts.",
                "Frontend Engineer",
                "Hybrid",
                1100000,
                "JavaScript, CSS, HTML",
                "Create responsive billing screens, improve keyboard navigation and measure page performance.",
            ),
            (
                "Ripple Desk",
                "Mumbai",
                "We make customer support tools for growing teams.",
                "QA Engineer",
                "Remote",
                740000,
                "Selenium, Python, API testing",
                "Automate ticket routing tests and work with developers to reproduce defects.",
            ),
            (
                "Lumen Cloud",
                "Delhi",
                "We operate deployment tools for software teams.",
                "Cloud Intern",
                "On-site",
                300000,
                "Linux, Git, Python",
                "Work with a mentor to improve deployment checks and document service monitoring.",
            ),
        ]
        for i, (
            name,
            city,
            about,
            title,
            mode,
            salary,
            skills,
            description,
        ) in enumerate(companies, 1):
            username = f"demo_employer_{i}"
            email = username + "@example.invalid"
            u, created = User.objects.get_or_create(
                username=username, defaults={"role": "recruiter", "email": email}
            )
            if created:
                u.set_unusable_password()
                u.save()
            if u.email != email or not u.recruiter:
                raise CommandError("Reserved demo username already used.")
            company, _ = Company.objects.get_or_create(
                owner=u, defaults=dict(name=name, city=city, about=about)
            )
            Job.objects.get_or_create(
                company=company,
                title=title,
                defaults=dict(
                    city=city,
                    mode=mode,
                    kind="Internship" if i == 6 else "Full-time",
                    skills=skills,
                    salary=salary,
                    description=description,
                    deadline=timezone.localdate() + timedelta(days=45),
                ),
            )
        self.stdout.write("Demo listings ready.")
