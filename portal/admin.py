from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Application, Candidate, Company, Event, Job, Notice, Saved, User

admin.site.site_header = "Rolemint administration"


@admin.register(User)
class Accounts(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Portal", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Portal", {"fields": ("email", "role")}),
    )
    list_display = ("username", "email", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")

    def get_readonly_fields(self, request, obj=None):
        locked = ("role",) if obj else ()
        if request.user.is_superuser:
            return locked
        return locked + ("is_staff", "is_superuser", "groups", "user_permissions")

    def has_change_permission(self, request, obj=None):
        if obj and (obj.is_staff or obj.is_superuser) and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if not request.user.is_superuser and (
            obj is None or obj.is_staff or obj.is_superuser
        ):
            return False
        return super().has_delete_permission(request, obj)


@admin.register(Job)
class Posts(admin.ModelAdmin):
    list_display = ("title", "company", "city", "published", "deadline")
    search_fields = ("title", "company__name")
    list_filter = ("published", "mode", "kind")

    def get_readonly_fields(self, request, obj=None):
        return ("company",) if obj else ()


@admin.register(Application)
class Submissions(admin.ModelAdmin):
    list_display = ("candidate", "job", "status", "created")
    list_filter = ("status",)
    search_fields = ("candidate__username", "job__title")
    readonly_fields = ("candidate", "job", "cover", "status", "created")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Event)
class History(admin.ModelAdmin):
    list_display = ("application", "stage", "created")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.site_title = "Rolemint"
admin.site.index_title = "Platform management"


@admin.register(Company)
class Companies(admin.ModelAdmin):
    list_display = ("name", "owner", "city", "website")
    search_fields = ("name", "owner__username", "city")

    def get_readonly_fields(self, request, obj=None):
        return ("owner",) if obj else ()

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "owner":
            kwargs["queryset"] = User.objects.filter(role="recruiter", is_staff=False)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Candidate)
class Profiles(admin.ModelAdmin):
    list_display = ("user", "headline", "city")
    search_fields = ("user__username", "user__email", "skills")

    def get_readonly_fields(self, request, obj=None):
        return ("user",) if obj else ()

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            kwargs["queryset"] = User.objects.filter(role="candidate", is_staff=False)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Notice)
class Notices(admin.ModelAdmin):
    list_display = ("user", "message", "seen", "created")
    list_filter = ("seen",)
    search_fields = ("user__username", "message")


@admin.register(Saved)
class Bookmarks(admin.ModelAdmin):
    list_display = ("user", "job", "created")
    search_fields = ("user__username", "job__title")
