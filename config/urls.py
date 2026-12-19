from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from portal import views as v

urlpatterns = [
    path("account/", v.account, name="account"),
    path("admin/", admin.site.urls),
    path(
        "login/",
        auth.LoginView.as_view(
            template_name="form.html",
            extra_context={"title": "Welcome back", "action": "Log in"},
        ),
        name="login",
    ),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path(
        "password/",
        auth.PasswordChangeView.as_view(
            template_name="form.html",
            success_url="/dashboard/",
            extra_context={"title": "Change password", "action": "Update password"},
        ),
        name="password",
    ),
    path("", v.home, name="home"),
    path("jobs/", v.listings, name="listings"),
    path("jobs/<int:pk>/", v.detail, name="detail"),
    path("companies/<int:pk>/", v.company, name="company"),
    path("register/", v.register, name="register"),
    path("profile/", v.profile, name="profile"),
    path("dashboard/", v.dashboard, name="dashboard"),
    path("manage/", v.manage, name="manage"),
    path("manage/<int:pk>/", v.job_edit, name="job_edit"),
    path("manage/<int:pk>/delete/", v.job_delete, name="job_delete"),
    path("saved/", v.saved, name="saved"),
    path("jobs/<int:pk>/save/", v.bookmark, name="bookmark"),
    path("jobs/<int:pk>/apply/", v.apply, name="apply"),
    path("applications/", v.applications, name="applications"),
    path("applications/<int:pk>/", v.application, name="application"),
    path("applications/<int:pk>/status/", v.change, name="change"),
    path("applications/<int:pk>/resume/", v.download, name="download"),
    path("notifications/", v.notices, name="notices"),
    path("reports/", v.reports, name="reports"),
    path("resume/", v.download, name="resume"),
    path("manage/new/", v.job_edit, name="new"),
]
