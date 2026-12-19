import secrets
from datetime import timedelta
from io import BytesIO
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from django.utils import timezone
from pypdf import PdfWriter
from .models import User, Candidate, Company, Job, Application, Saved, Notice


def pdf():
    out = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(out)
    return SimpleUploadedFile("cv.pdf", out.getvalue(), content_type="application/pdf")


class PortalTests(TestCase):
    def test_account_update(self):
        self.client.force_login(self.c)
        self.pages("/account/")
        data = dict(first_name="Alex", email=self.r.email, role="recruiter")
        self.assertContains(self.client.post("/account/", data), "already registered")
        data["email"] = "alex@example.org"
        self.assertRedirects(self.client.post("/account/", data), "/dashboard/")
        self.c.refresh_from_db()
        self.assertTrue(self.c.candidate)
        self.assertEqual(self.c.email, data["email"])

    def setUp(self):
        self.r = User.objects.create_user(
            "owner", "owner@example.org", role="recruiter"
        )
        self.c = User.objects.create_user("person", "person@example.org")
        self.company = Company.objects.create(
            owner=self.r, name="Studio", city="Goa", about="Design"
        )
        self.data = dict(
            title="Designer",
            mode="Remote",
            kind="Full-time",
            city="Goa",
            salary=700000,
            deadline=timezone.localdate() + timedelta(days=10),
            skills="CSS",
            description="Design websites",
            published=True,
        )
        self.job = Job.objects.create(company=self.company, **self.data)
        self.path = f"/jobs/{self.job.pk}/"

    def pages(self, *urls):
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def submit(self):
        self.client.force_login(self.c)
        self.assertEqual(
            self.client.post(
                self.path + "apply/", {"upload": pdf(), "cover": "Hello"}
            ).status_code,
            302,
        )
        app = Application.objects.get()
        return f"/applications/{app.pk}/"

    def test_accounts(self):
        self.pages(
            "/",
            "/login/",
            "/register/",
            "/jobs/",
            self.path,
            f"/companies/{self.company.pk}/",
        )
        for role in ["candidate", "recruiter"]:
            pw = secrets.token_urlsafe(24)
            data = dict(
                username=role,
                email=role + "@example.org",
                first_name="New",
                role=role,
                password1=pw,
                password2=pw,
                is_staff="on",
            )
            self.assertRedirects(self.client.post("/register/", data), "/profile/")
            self.assertFalse(User.objects.get(username=role).is_staff)
            self.pages("/dashboard/", "/password/", "/profile/")
            if role == "recruiter":
                self.assertRedirects(
                    self.client.post(
                        "/profile/", dict(name="Test", city="Pune", about="Hello")
                    ),
                    "/dashboard/",
                )
            self.client.post("/logout/")
            self.assertRedirects(
                self.client.post("/login/", dict(username=role, password=pw)),
                "/dashboard/",
            )
            self.client.post("/logout/")
        self.assertContains(
            self.client.post("/register/", dict(data, role="admin")),
            "Select a valid choice",
        )

    def test_search_save(self):
        self.client.force_login(self.c)
        self.assertContains(
            self.client.get(
                "/jobs/?q=css&city=go&minimum=600000&kind=Full-time&mode=Remote"
            ),
            "Designer",
        )
        self.assertNotContains(self.client.get("/jobs/?minimum=800000"), "Designer")
        self.client.post(self.path + "save/")
        self.assertContains(self.client.get("/saved/"), "Designer")
        self.client.post(self.path + "save/", {"remove": 1})
        self.assertFalse(Saved.objects.exists())
        self.assertEqual(self.client.get("/manage/").status_code, 403)

    def test_postings(self):
        self.client.force_login(self.r)
        self.pages("/manage/", "/manage/new/", f"/manage/{self.job.pk}/")
        self.assertRedirects(
            self.client.post("/manage/new/", dict(self.data, title="Engineer")),
            "/manage/",
        )
        j = Job.objects.get(title="Engineer")
        url = f"/manage/{j.pk}/"
        self.client.post(url, dict(self.data, title="Editor"))
        self.assertTrue(Job.objects.filter(title="Editor").exists())
        self.client.post(url + "delete/")
        self.assertFalse(Job.objects.filter(pk=j.pk).exists())

    def test_flow(self):
        url = self.submit()
        self.pages(
            url,
            "/reports/",
            "/applications/",
            "/dashboard/",
            "/notifications/",
            self.path,
        )
        self.client.post(self.path + "apply/", {"upload": pdf()})
        self.assertEqual(Application.objects.count(), 1)
        self.assertEqual(
            self.client.post(url + "status/", {"status": "Hired"}).status_code, 403
        )
        self.client.force_login(self.r)
        self.pages("/reports/", "/dashboard/", "/applications/", "/notifications/", url)
        self.assertEqual(Notice.objects.filter(user=self.r).count(), 1)
        self.assertTrue(
            b"".join(self.client.get(url + "resume/").streaming_content).startswith(
                b"%PDF"
            )
        )
        self.client.post(url + "status/", {"status": "Interview"})
        self.client.post(f"/manage/{self.job.pk}/delete/")
        self.assertTrue(Job.objects.filter(pk=self.job.pk).exists())
        self.client.force_login(self.c)
        self.assertContains(self.client.get("/notifications/"), "Interview")
        self.client.post("/notifications/")
        self.assertFalse(Notice.objects.filter(user=self.c, seen=False).exists())
        self.client.post(url + "status/", {"status": "Withdrawn"})
        app = Application.objects.get()
        self.assertEqual(app.status, "Withdrawn")
        self.assertEqual(app.events.count(), 3)

    def test_profile(self):
        self.client.force_login(self.c)
        self.pages(self.path + "apply/")
        self.assertContains(self.client.post(self.path + "apply/"), "Please attach")
        self.assertContains(
            self.client.post(
                "/profile/", {"upload": SimpleUploadedFile("cv.pdf", b"bad")}
            ),
            "valid PDF",
        )
        self.assertRedirects(
            self.client.post("/profile/", {"upload": pdf(), "skills": "CSS"}),
            "/dashboard/",
        )
        self.pages("/profile/")
        self.assertEqual(Candidate.objects.get().skills, "CSS")
        self.assertEqual(self.client.get("/resume/").status_code, 200)
        self.client.post(self.path + "apply/")
        self.client.post("/profile/", {"remove": "on"})
        self.assertIsNone(Candidate.objects.get().resume)
        self.assertTrue(Application.objects.get().resume)

    def test_privacy(self):
        url = self.submit()
        for role in ["recruiter", "candidate"]:
            other = User.objects.create_user(role, role + "@example.org", role=role)
            self.client.force_login(other)
            for suffix in ["", "resume/"]:
                self.assertEqual(self.client.get(url + suffix).status_code, 404)
            self.assertEqual(
                self.client.post(url + "status/", {"status": "Hired"}).status_code, 404
            )
            self.assertNotContains(self.client.get("/reports/"), "Designer")
        Job.objects.update(published=False)
        self.assertEqual(self.client.get(self.path + "apply/").status_code, 404)
        self.assertEqual(self.client.get(self.path).status_code, 404)
        self.assertEqual(
            Client(enforce_csrf_checks=True).post("/login/").status_code, 403
        )

    def test_admin(self):
        url = self.submit()
        admin = User.objects.create_superuser(
            "boss", "boss@example.org", secrets.token_urlsafe(24)
        )
        self.client.force_login(admin)
        self.pages(
            "/dashboard/",
            "/admin/",
            "/admin/portal/user/",
            "/admin/portal/job/",
            "/admin/portal/application/",
            url,
            "/applications/",
            "/reports/",
        )
        self.client.post(url + "status/", {"status": "Hired"})
        self.assertEqual(Application.objects.get().status, "Hired")
        self.assertEqual(
            self.client.post(url + "status/", {"status": "Interview"}).status_code, 403
        )

    def test_commands(self):
        from django.core.management import call_command

        call_command("demo")
        call_command("demo")
        self.assertEqual(Job.objects.count(), 7)
        self.assertContains(self.client.get("/"), "Django Developer")
        call_command("verify_portal")
        self.assertEqual(Job.objects.count(), 7)
        self.assertFalse(Application.objects.exists())

    def test_staff_scope(self):
        from django.contrib.auth.models import Permission

        url = self.submit()
        staff = User.objects.create_user(
            "reviewer", "reviewer@example.org", is_staff=True
        )
        self.client.force_login(staff)
        self.assertNotContains(self.client.get("/dashboard/"), "Designer")
        for link in ["/reports/", "/applications/", "/reports/?format=csv"]:
            self.assertEqual(self.client.get(link).status_code, 403)
        for link in [url, url + "resume/"]:
            self.assertEqual(self.client.get(link).status_code, 404)
        staff.user_permissions.add(Permission.objects.get(codename="view_application"))
        self.pages(url, url + "resume/", "/reports/")
        self.assertEqual(
            self.client.post(url + "status/", {"status": "Interview"}).status_code, 403
        )
        staff.user_permissions.add(
            Permission.objects.get(codename="change_application")
        )
        self.assertRedirects(
            self.client.post(url + "status/", {"status": "Interview"}), url
        )

    def test_board_search_and_export(self):
        self.submit()
        self.client.force_login(self.r)
        self.assertContains(
            self.client.get("/applications/?view=board&q=person"), "Designer"
        )
        self.assertNotContains(self.client.get("/applications/?q=other"), "person")
        Job.objects.filter(pk=self.job.pk).update(title="=1+1")
        response = self.client.get("/reports/?format=csv")
        self.assertIn("'=1+1", response.content.decode("utf8"))
        self.client.force_login(
            User.objects.create_user("other", "other@example.org", role="recruiter")
        )
        self.assertNotIn(
            "=1+1", self.client.get("/reports/?format=csv").content.decode("utf8")
        )

    def test_stale_decision(self):
        url = self.submit()
        self.client.force_login(self.r)
        self.client.post(
            url + "status/", {"status": "Reviewing", "previous": "Submitted"}
        )
        self.client.post(
            url + "status/", {"status": "Rejected", "previous": "Submitted"}
        )
        app = Application.objects.get()
        self.assertEqual(app.status, "Reviewing")
        self.assertEqual(app.events.count(), 2)
        self.assertContains(
            self.client.get("/dashboard/"), "1 submitted in the last 7 days"
        )

    def test_pdf_boundaries_and_expiry(self):
        self.client.force_login(self.c)
        for file in [
            SimpleUploadedFile("bad.txt", pdf().read()),
            SimpleUploadedFile("oversize.pdf", b"X" * (5 * 1024**2 + 1)),
        ]:
            self.assertContains(
                self.client.post("/profile/", {"upload": file}), "Choose a PDF"
            )
        Job.objects.filter(pk=self.job.pk).update(
            deadline=timezone.localdate() - timedelta(days=1)
        )
        self.assertNotContains(self.client.get("/jobs/"), "Designer")
        self.assertEqual(
            self.client.post(self.path + "apply/", {"upload": pdf()}).status_code, 404
        )
        self.assertFalse(Application.objects.exists())

    def test_scoped_changes_and_csrf(self):
        other = User.objects.create_user(
            "second", "second@example.org", role="recruiter"
        )
        Company.objects.create(owner=other, name="Other", city="Pune", about="Other")
        self.client.force_login(other)
        for suffix in ["", "delete/"]:
            self.assertEqual(
                self.client.post(
                    f"/manage/{self.job.pk}/" + suffix, self.data
                ).status_code,
                404,
            )
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.r)
        self.assertEqual(
            browser.post(f"/manage/{self.job.pk}/delete/").status_code, 403
        )
        self.assertTrue(Job.objects.filter(pk=self.job.pk).exists())

    def test_profile_completeness(self):
        self.client.force_login(self.c)
        self.assertContains(self.client.get("/dashboard/"), "0% complete")
        self.client.post(
            "/profile/",
            dict(
                headline="Developer",
                city="Goa",
                skills="CSS",
                bio="Hello",
                upload=pdf(),
            ),
        )
        self.assertContains(self.client.get("/dashboard/"), "100% complete")

    def test_opening_metric_and_admin_filters(self):
        self.client.force_login(self.r)
        self.assertContains(
            self.client.get("/dashboard/"), "Open jobs<strong>1</strong>"
        )
        Job.objects.update(published=False)
        self.assertContains(
            self.client.get("/dashboard/"), "Open jobs<strong>0</strong>"
        )
        user = User.objects.create_superuser(
            "operator", "operator@example.org", secrets.token_urlsafe(24)
        )
        self.client.force_login(user)
        self.assertContains(
            self.client.get("/dashboard/"), "Open jobs<strong>0</strong>"
        )
        for role in ["candidate", "recruiter"]:
            self.pages("/admin/portal/user/?role__exact=" + role + "&is_staff__exact=0")
