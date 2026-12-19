from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from pypdf import PdfReader
from .models import User, Candidate, Company, Job, Application


class Register(UserCreationForm):
    first_name = forms.CharField(max_length=150)

    class Meta:
        model = User
        fields = ["role", "first_name", "last_name", "email", "username"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email


class AccountForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if (
            User.objects.exclude(pk=self.instance.pk)
            .filter(email__iexact=email)
            .exists()
        ):
            raise forms.ValidationError("This email is already registered.")
        return email


class ResumeField(forms.FileField):
    def __init__(self):
        super().__init__(
            required=False,
            label="Upload résumé",
            help_text="PDF up to 5 MB. Leave blank to use your saved résumé.",
            widget=forms.FileInput(attrs={"accept": ".pdf"}),
        )

    def clean(self, data, initial=None):
        file = super().clean(data, initial)
        if not file:
            return None
        if file.size > 5 * 1024**2 or not file.name.lower().endswith(".pdf"):
            raise forms.ValidationError("Choose a PDF up to 5 MB.")
        try:
            if file.read(5) != b"%PDF-":
                raise ValueError
            file.seek(0)
            pdf = PdfReader(file, strict=True)
            if pdf.is_encrypted or not len(pdf.pages):
                raise ValueError
        except Exception as exc:
            raise forms.ValidationError(
                "Choose a valid PDF without password protection."
            ) from exc
        file.seek(0)
        return file.read()


class ProfileForm(forms.ModelForm):
    upload = ResumeField()
    remove = forms.BooleanField(required=False, label="Remove saved résumé")

    class Meta:
        model = Candidate
        fields = ["headline", "city", "skills", "bio"]

    def clean(self):
        data = super().clean()
        if data.get("remove") and data.get("upload"):
            raise forms.ValidationError("Choose either remove or upload.")
        return data


class CompanyForm(forms.ModelForm):
    def clean_website(self):
        value = self.cleaned_data.get("website", "")
        if value and not value.lower().startswith(("https://", "http://")):
            raise forms.ValidationError("Use an HTTP or HTTPS website address.")
        return value

    class Meta:
        model = Company
        fields = ["name", "city", "website", "about"]


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            "title",
            "city",
            "kind",
            "mode",
            "salary",
            "skills",
            "description",
            "deadline",
            "published",
        ]
        widgets = {
            "deadline": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
        }

    def clean(self):
        data = super().clean()
        if (
            data.get("published")
            and data.get("deadline")
            and data["deadline"] < timezone.localdate()
        ):
            self.add_error("deadline", "Choose today or a future date to publish.")
        return data


class ApplyForm(forms.ModelForm):
    upload = ResumeField()

    class Meta:
        model = Application
        fields = ["cover"]


class Filters(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=120,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Job title, skill or company",
                "aria-label": "Job title, skill or company",
            }
        ),
    )
    city = forms.CharField(
        required=False,
        max_length=90,
        widget=forms.TextInput(attrs={"placeholder": "City", "aria-label": "City"}),
    )
    mode = forms.ChoiceField(
        required=False,
        choices=[("", "Work mode")] + Job._meta.get_field("mode").choices,
        widget=forms.Select(attrs={"aria-label": "Work mode"}),
    )
    kind = forms.ChoiceField(
        required=False,
        choices=[("", "Job type")] + Job._meta.get_field("kind").choices,
        widget=forms.Select(attrs={"aria-label": "Job type"}),
    )
    minimum = forms.IntegerField(
        required=False,
        min_value=0,
        max_value=2147483647,
        widget=forms.NumberInput(
            attrs={"placeholder": "Min ₹ / year", "aria-label": "Minimum annual pay"}
        ),
    )
