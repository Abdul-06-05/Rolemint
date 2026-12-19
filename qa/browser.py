import os, sys, secrets
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
sys.argv = ["manage.py", "test"]
os.environ["DJANGO_SETTINGS_MODULE"] = "config.test_settings"
import django

django.setup()
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test.runner import DiscoverRunner
from portal.models import User, Company, Job, Application
from portal.tests import pdf
from playwright.sync_api import sync_playwright


class Layout(StaticLiveServerTestCase):
    def test_browser(self):
        call_command("demo")
        pw = secrets.token_urlsafe(20)
        c = User.objects.create_user("qa", "qa@example.invalid", pw)
        r = User.objects.get(username="demo_employer_1")
        r.set_password(pw)
        r.save()
        admin = User.objects.create_superuser(
            "qa_staff", "qa_staff@example.invalid", pw
        )
        j = r.company.jobs.get()
        detail = f"/jobs/{j.pk}/"
        with sync_playwright() as engine:
            browser = engine.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(reduced_motion="reduce")
            page.set_default_timeout(6000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))

            def check(url, name=None):
                for w, h in [(1366, 920), (820, 1024), (390, 844)]:
                    page.set_viewport_size(dict(width=w, height=h))
                    res = page.goto(self.live_server_url + url)
                    self.assertEqual(res.status, 200, url)
                    if name and os.getenv("QA_SCREENSHOTS"):
                        page.screenshot(path=str(root / f"{name}{w}.png"))
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth"
                        ),
                        (url, w),
                    )
                    if name in ["staff", "recruiter"]:
                        self.assertEqual(
                            page.locator(".stats strong").nth(1).inner_text(),
                            "6" if name == "staff" else "1",
                        )
                    if w <= 820 and page.locator("#menu").count():
                        page.locator("#menu").click()
                        self.assertTrue(page.locator("#navigation").is_visible())
                        page.locator("#menu").click()
                print("Passed", url, flush=True)

            def login(name):
                page.context.clear_cookies()
                page.goto(self.live_server_url + "/login/")
                page.fill("#id_username", name)
                page.fill("#id_password", pw)
                page.locator(".editor form>button").click()
                page.wait_for_url("**/dashboard/")

            check("/", "home")
            check("/register/")
            check("/login/")
            check("/jobs/", "jobs")
            login("qa")
            check("/profile/")
            check("/account/")
            check("/password/")
            check("/saved/")
            check("/notifications/")
            check("/companies/" + str(r.company.pk) + "/")
            check(detail)
            check(detail + "apply/")
            page.set_input_files(
                "#id_upload",
                dict(
                    name="resume.pdf", mimeType="application/pdf", buffer=pdf().read()
                ),
            )
            page.locator(".editor form>button").click()
            page.wait_for_url("**/applications/*/")
            appurl = page.url.replace(self.live_server_url, "")
            check("/dashboard/", "candidate")
            check("/applications/")
            check("/reports/")
            login("demo_employer_1")
            check("/manage/")
            check("/manage/new/")
            check("/manage/" + str(j.pk) + "/")
            check("/applications/?view=board")
            check(appurl)
            page.select_option("select[name=status]", "Interview")
            page.locator(".stage button").click()
            page.locator("#confirm button[value=cancel]").click()
            page.locator(".stage button").click()
            page.locator("#confirm button[value=yes]").click()
            page.wait_for_selector('h2:text-is("Interview")')
            check("/dashboard/", "recruiter")
            login("qa_staff")
            check("/dashboard/", "staff")
            check("/admin/")
            check("/admin/portal/job/")
            check("/admin/portal/user/")
            self.assertFalse(errors, errors)
            browser.close()


if __name__ == "__main__":
    sys.exit(bool(DiscoverRunner(verbosity=1).run_tests(["__main__.Layout"])))
