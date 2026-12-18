from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from .access import ROLES
from .forms import DateWidget, UserChoice
from .models import Pause, PayRate, Trial


class TrialForm(forms.ModelForm):
    class Meta:
        model = Trial
        fields = ["group", "name", "day", "note"]
        widgets = {"day": DateWidget()}


class TrialEnrollmentForm(forms.Form):
    code = forms.CharField(
        label="O‘quvchi kodi",
        max_length=32,
        help_text="Avvaldan o‘qisa, uning mavjud kodini kiriting. Yangi kod yangi profil yaratadi.",
    )
    start = forms.DateField(
        label="Boshlanish kuni", initial=timezone.localdate, widget=DateWidget()
    )


class PauseForm(forms.ModelForm):
    class Meta:
        model = Pause
        fields = ["start", "end", "note"]
        widgets = {"start": DateWidget(), "end": DateWidget()}

    def clean(self):
        data = super().clean()
        a, b = data.get("start"), data.get("end")
        if a and b:
            e = self.instance.enrollment
            if a > b or a < e.start or (e.end and b > e.end):
                raise forms.ValidationError("Tanaffus a’zolik muddatiga mos emas.")
            if e.pauses.filter(start__lte=b, end__gte=a).exists():
                raise forms.ValidationError("Bu muddatda boshqa tanaffus bor.")
            if e.attendance_set.filter(lesson__day__range=(a, b), lesson__state="done").exists():
                raise forms.ValidationError(
                    "Davomat tasdiqlangan kunlarga tanaffus qo‘yib bo‘lmaydi."
                )
        return data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        labels = {"first_name": "Ism", "last_name": "Familiya", "email": "Elektron pochta"}


class RecommendationForm(forms.Form):
    reason = forms.CharField(
        label="A’lochilikka tavsiya asosi",
        max_length=180,
        widget=forms.TextInput(attrs={"placeholder": "Masalan, yakuniy testda 96 ball"}),
    )


def month_field(label):
    return forms.DateField(
        label=label, input_formats=["%Y-%m"], widget=forms.TextInput(attrs={"type": "month"})
    )


class DecisionForm(forms.Form):
    action = forms.ChoiceField(
        label="Qaror", choices=[("approved", "Tasdiqlash"), ("rejected", "Rad etish")]
    )
    start = month_field("Birinchi oy")
    end = month_field("Oxirgi oy")
    percent = forms.IntegerField(label="Chegirma (%)", min_value=1, max_value=100, required=False)
    note = forms.CharField(label="Izoh (rad etilsa majburiy)", required=False, max_length=170)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["start"].required = self.fields["end"].required = False

    def clean(self):
        data = super().clean()
        if data.get("action") == "approved":
            if (
                not all(data.get(k) for k in ("start", "end", "percent"))
                or data["end"] < data["start"]
            ):
                raise forms.ValidationError("Tasdiqlash uchun oylar va foizni to‘g‘ri kiriting.")
        elif not data.get("note"):
            raise forms.ValidationError("Rad etish sababini kiriting.")
        return data


class RateForm(forms.ModelForm):
    teacher = UserChoice(
        label="O‘qituvchi",
        queryset=User.objects.filter(groups__name=ROLES["teacher"], is_active=True),
    )
    month = month_field("Boshlanish oyi")

    class Meta:
        model = PayRate
        fields = ["teacher", "month", "mode", "rate"]

    def clean(self):
        data = super().clean()
        amount = data.get("rate")
        if amount is not None:
            if data.get("mode") == "percent" and amount > 100:
                self.add_error("rate", "Foiz 100 dan oshmaydi.")
            if data.get("mode") == "lesson" and amount != int(amount):
                self.add_error("rate", "Butun so‘mda kiriting.")
        return data
