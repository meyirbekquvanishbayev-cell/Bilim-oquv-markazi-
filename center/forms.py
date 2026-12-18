from django import forms
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.db.models import Q
from django.utils import timezone

from .access import ROLES
from .models import (
    DAYS,
    CourseGroup,
    Discount,
    Enrollment,
    Guardian,
    Lesson,
    Payment,
    Student,
)


class DateWidget(forms.DateInput):
    def __init__(self):
        super().__init__(format="%Y-%m-%d", attrs={"type": "date"})


class UserChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.get_full_name() or obj.username


class CourseForm(forms.ModelForm):
    teacher = UserChoice(
        label="O‘qituvchi",
        queryset=User.objects.filter(is_active=True, groups__name=ROLES["teacher"]),
    )
    days = forms.MultipleChoiceField(
        label="Dars kunlari", choices=list(enumerate(DAYS)), widget=forms.CheckboxSelectMultiple
    )

    class Meta:
        model = CourseGroup
        fields = [
            "name",
            "subject",
            "teacher",
            "room",
            "start",
            "duration",
            "days",
            "fee",
            "due_day",
            "active",
        ]
        widgets = {"start": forms.TimeInput(format="%H:%M", attrs={"type": "time"})}


class GuardianForm(forms.ModelForm):
    class Meta:
        model = Guardian
        fields = ["name", "phone"]


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["code", "name", "guardians"]
        widgets = {"guardians": forms.CheckboxSelectMultiple}


class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ["group", "start", "end"]
        widgets = {"start": DateWidget(), "end": DateWidget()}

    def clean(self):
        data = super().clean()
        if "start" in data and "group" in data:
            query = Enrollment.objects.filter(
                student=self.instance.student, group=data["group"]
            ).exclude(pk=self.instance.pk)
            if data.get("end"):
                query = query.filter(start__lte=data["end"])
                if data["end"] < data["start"]:
                    raise forms.ValidationError("Sanalarni tekshiring.")
            if query.filter(Q(end=None) | Q(end__gte=data["start"])).exists():
                raise forms.ValidationError("Bu davr uchun guruhga a’zolik mavjud.")
        return data


class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ["group", "day", "start"]
        widgets = {"day": DateWidget(), "start": forms.TimeInput(attrs={"type": "time"})}


class DiscountForm(forms.ModelForm):
    start = forms.DateField(
        label="Birinchi oy",
        input_formats=["%Y-%m"],
        widget=forms.TextInput(attrs={"type": "month"}),
    )
    end = forms.DateField(
        label="Oxirgi oy", input_formats=["%Y-%m"], widget=forms.TextInput(attrs={"type": "month"})
    )

    class Meta:
        model = Discount
        fields = ["enrollment", "kind", "percent", "start", "end", "note"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["enrollment"].queryset = Enrollment.objects.select_related(
            "student", "group"
        ).order_by("student__name")

    def clean(self):
        data = super().clean()
        if "end" in data and "start" in data and data["end"] < data["start"]:
            raise forms.ValidationError("Amal qilish muddatini tekshiring.")
        return data


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["reference", "day", "amount", "method"]
        widgets = {"day": DateWidget()}

    def clean_reference(self):
        return self.cleaned_data["reference"].strip().upper()

    def clean_day(self):
        day = self.cleaned_data["day"]
        if day > timezone.localdate():
            raise forms.ValidationError("To‘lov sanasi kelajakda bo‘la olmaydi.")
        return day


class StaffForm(forms.ModelForm):
    permissions = forms.MultipleChoiceField(
        label="Vakolatlar", choices=list(ROLES.items()), widget=forms.CheckboxSelectMultiple
    )
    password = forms.CharField(label="Parol", widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "is_active"]
        labels = {
            "first_name": "Ism",
            "last_name": "Familiya",
            "username": "Login",
            "is_active": "Faol",
        }
        help_texts = {"is_active": "", "username": ""}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["password"].help_text = "O‘zgartirmaslik uchun bo‘sh qoldiring."
            self.initial["permissions"] = [
                k for k, v in ROLES.items() if self.instance.groups.filter(name=v).exists()
            ]
        else:
            self.fields["password"].required = True

    def clean_password(self):
        password = self.cleaned_data.get("password")
        if password:
            validate_password(password, self.instance)
        return password

    def save(self):
        u = super().save(commit=False)
        if self.cleaned_data["password"]:
            u.set_password(self.cleaned_data["password"])
        u.save()
        u.groups.set(
            [
                Group.objects.get_or_create(name=ROLES[k])[0]
                for k in self.cleaned_data["permissions"]
            ]
        )
        return u
