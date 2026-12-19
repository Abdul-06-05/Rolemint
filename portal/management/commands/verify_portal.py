from uuid import uuid4
from io import BytesIO
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, connection
from django.test import Client
from django.conf import settings
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from pypdf import PdfWriter
from portal.models import Company, User, Job, Application, Notice


class Command(BaseCommand):
    help = "Exercise portal writes and reads in a rolled-back transaction on the configured database."

    @transaction.atomic
    def handle(self, **options):
        token = uuid4().hex[:12]

        def account(role):
            return User.objects.create_user(
                token + role, token + role + "@example.invalid", role=role
            )

        r = account("recruiter")
        c = account("candidate")
        company = Company.objects.create(
            owner=r, name=token, city="Pune", about="Verification"
        )
        job = Job.objects.create(
            company=company,
            title=token,
            city="Pune",
            description="Verification",
            skills="Python",
            mode="Remote",
            kind="Contract",
            deadline=timezone.localdate(),
        )
        client = Client(HTTP_HOST=settings.ALLOWED_HOSTS[0])

        def check(result, expected=200):
            if result.status_code != expected:
                raise CommandError(f"Unexpected HTTP status {result.status_code}")

        client.force_login(c)
        check(client.get("/jobs/?q=" + token))
        out = BytesIO()
        pdf = PdfWriter()
        pdf.add_blank_page(width=100, height=100)
        pdf.write(out)
        check(
            client.post(
                f"/jobs/{job.pk}/apply/",
                {"upload": SimpleUploadedFile("check.pdf", out.getvalue())},
            ),
            302,
        )
        app = Application.objects.get(candidate=c, job=job)
        client.force_login(r)
        check(client.get("/manage/"))
        url = f"/applications/{app.pk}/"
        download = client.get(url + "resume/")
        check(download)
        if b"".join(download.streaming_content) != out.getvalue():
            raise CommandError("PDF mismatch")
        check(client.post(url + "status/", {"status": "Interview"}), 302)
        check(client.get("/reports/"))
        if not Notice.objects.filter(user=c, application=app).exists():
            raise CommandError("Missing notice")
        transaction.set_rollback(True)
        self.stdout.write(
            f"{connection.vendor} workflow passed. Rolling back verification data."
        )
