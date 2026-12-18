from collections import Counter
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .access import ROLES, allow, audit, roles
from .events import inbox_for, notify, notify_role, reminders
from .models import (
    Allocation,
    Attendance,
    CourseGroup,
    Discount,
    Enrollment,
    Lesson,
    Pause,
    PayRate,
    Recommendation,
    Student,
    Trial,
)
from .services import end_of_month, parse_day
from .teaching_forms import (
    DecisionForm,
    PauseForm,
    ProfileForm,
    RateForm,
    RecommendationForm,
    TrialEnrollmentForm,
    TrialForm,
)
from .views import lessons_for, visible_groups

academic = allow("admin", "director", "teacher")
WEEK = ["Du", "Se", "Cho", "Pa", "Ju", "Sha", "Ya"]


def calendar_rows(groups, first, last):
    # Project upcoming slots without inserting future lessons just by viewing the calendar.
    today = timezone.localdate()
    rows = list(
        Lesson.objects.filter(group__in=groups, day__range=(first, last))
        .select_related("group")
        .order_by("day", "start")
    )
    slots = {(l.group_id, l.day, l.start) for l in rows}
    for g in groups.filter(active=True):
        day = max(first, today)
        while day <= last:
            if str(day.weekday()) in g.days and (g.pk, day, g.start) not in slots:
                rows.append(Lesson(group=g, day=day, start=g.start))
            day += timedelta(days=1)
    for l in rows:
        if l.group.duration:
            l.finish = (
                datetime.combine(l.day, l.start) + timedelta(minutes=l.group.duration)
            ).time()
    return sorted(rows, key=lambda l: (l.day, l.start))


def stats(marks):
    counts = Counter(marks.values_list("status", flat=True))
    total = sum(counts.values())
    present = counts["present"] + counts["late"]
    return dict(
        total=total,
        present=present,
        missed=total - present,
        late=counts["late"],
        percent=round(100 * present / total) if total else None,
    )


@allow("teacher")
def dashboard(request):
    now = timezone.localtime()
    day = now.date()
    groups = CourseGroup.objects.filter(teacher=request.user, active=True)
    lessons = list(lessons_for(request.user, day).filter(group__in=groups))
    reminders(request.user, lessons)
    upcoming = calendar_rows(groups, day, day + timedelta(days=7))
    next_lesson = next(
        (
            l
            for l in upcoming
            if l.state in ["new", "draft"] and (l.day > day or l.start >= now.time())
        ),
        None,
    )
    marks = Attendance.objects.filter(
        lesson__group__in=groups, lesson__state="done", lesson__day__range=(day.replace(day=1), day)
    )
    return render(
        request,
        "teacher/home.html",
        dict(
            groups_count=groups.count(),
            students_count=Enrollment.objects.attending(day)
            .filter(group__in=groups)
            .values("student")
            .distinct()
            .count(),
            lessons=lessons,
            next_lesson=next_lesson,
            finished=sum(l.state == "done" for l in lessons),
            stats=stats(marks),
            notices=inbox_for(request.user, False)[:4],
            trials=Trial.objects.filter(group__in=groups, day=day).count(),
            makeup=Attendance.objects.filter(
                lesson__group__in=groups, makeup_day=day, made_up=False
            ).count(),
        ),
    )


@academic
def timetable(request):
    day = parse_day(request.GET.get("date"))
    first = day - timedelta(days=day.weekday())
    last = first + timedelta(days=6)
    groups = visible_groups(request.user)
    rows = calendar_rows(groups, first, last)
    slots = [
        dict(day=first + timedelta(days=i), name=WEEK[i], rows=[], makeups=[], trials=[])
        for i in range(7)
    ]
    for l in rows:
        slots[l.day.weekday()]["rows"].append(l)
    for a in (
        Attendance.objects.filter(lesson__group__in=groups, makeup_day__range=(first, last))
        .select_related("lesson__group", "enrollment__student")
        .order_by("makeup_time")
    ):
        slots[a.makeup_day.weekday()]["makeups"].append(a)
    for t in Trial.objects.filter(group__in=groups, day__range=(first, last)).select_related(
        "group"
    ):
        slots[t.day.weekday()]["trials"].append(t)
    return render(
        request,
        "teacher/timetable.html",
        dict(
            slots=slots,
            first=first,
            last=last,
            prev=first - timedelta(days=7),
            after=first + timedelta(days=7),
        ),
    )


@academic
def members(request, pk):
    group = get_object_or_404(visible_groups(request.user), pk=pk)
    day = timezone.localdate()
    rows = (
        Enrollment.objects.filter(group=group)
        .select_related("student")
        .prefetch_related("pauses", "proposals")
        .order_by("student__name")
    )
    if not request.GET.get("history"):
        rows = rows.filter(Q(end=None) | Q(end__gte=day))
    for e in rows:
        e.pause = next((p for p in e.pauses.all() if p.start <= day <= p.end), None)
        e.latest = next(iter(sorted(e.proposals.all(), key=lambda x: -x.pk)), None)
    return render(request, "teacher/members.html", dict(group=group, entries=rows))


@allow("teacher", "admin")
@transaction.atomic
def pause(request, pk):
    enrollment = get_object_or_404(
        Enrollment.objects.select_for_update(), pk=pk, group__in=visible_groups(request.user)
    )
    form = PauseForm(
        request.POST or None, instance=Pause(enrollment=enrollment, author=request.user)
    )
    if request.method == "POST" and form.is_valid():
        item = form.save()
        desc = f"{enrollment} · {item.start} – {item.end}"
        audit(request.user, "Tanaffus", desc)
        notify_role(
            "admin",
            "O‘quvchi tanaffusda",
            desc,
            reverse("student", args=[enrollment.student_id]),
            enrollment.group,
        )
        messages.success(request, "Tanaffus saqlandi. Oldin ochilgan hisoblar o‘zgarmadi.")
        return redirect("members", pk=enrollment.group_id)
    return render(
        request,
        "teacher/pause.html",
        dict(form=form, entry=enrollment, items=enrollment.pauses.order_by("-start")),
    )


@allow("admin", "teacher")
@require_POST
@transaction.atomic
def resume(request, pk):
    p = get_object_or_404(
        Pause.objects.select_for_update(),
        pk=pk,
        enrollment__group__in=visible_groups(request.user),
        end__gte=timezone.localdate(),
    )
    e = p.enrollment
    audit(request.user, "Tanaffus to‘xtatildi", f"{e} · {p.start} – {p.end}")
    if p.start >= timezone.localdate():
        p.delete()
    else:
        p.end = timezone.localdate() - timedelta(days=1)
        p.save()
    return redirect("members", pk=e.group_id)


@academic
def trials(request):
    groups = visible_groups(request.user)
    qs = (
        Trial.objects.filter(group__in=groups)
        .select_related("group", "enrollment__student")
        .order_by("-day", "-pk")
    )
    if request.GET.get("state"):
        qs = qs.filter(state=request.GET["state"])
    return render(
        request, "teacher/trials.html", dict(rows=qs, states=Trial._meta.get_field("state").choices)
    )


@allow("teacher", "admin")
def trial_add(request):
    form = TrialForm(request.POST or None)
    form.fields["group"].queryset = visible_groups(request.user).filter(active=True)
    if request.method == "POST" and form.is_valid():
        t = form.save()
        audit(request.user, "Sinov darsi", f"{t.name} · {t.group} · {t.day}")
        return redirect("trials")
    return render(
        request, "form.html", dict(form=form, heading="Sinov darsiga yozish", back="trials")
    )


@allow("teacher", "admin")
@require_POST
@transaction.atomic
def trial_result(request, pk):
    trial = get_object_or_404(
        Trial.objects.select_for_update(),
        pk=pk,
        group__in=visible_groups(request.user),
        enrollment=None,
    )
    state = request.POST.get("state")
    if state not in dict(Trial._meta.get_field("state").choices) or (
        trial.day > timezone.localdate() and state not in ("declined", "planned")
    ):
        messages.error(request, "Sinov kuni va natijani tekshiring.")
    elif state != trial.state:
        trial.state = state
        trial.save()
        audit(
            request.user,
            "Sinov natijasi",
            f"{trial.name} · {trial.group} · {trial.get_state_display()}",
        )
        if state == "joined":
            notify_role(
                "admin",
                "Sinovdan kursga",
                f"{trial.name} · {trial.group}. A’zolikni tekshiring.",
                reverse("trials"),
                trial.group,
            )
    return redirect("trials")


@allow("admin")
@transaction.atomic
def trial_join(request, pk):
    t = get_object_or_404(Trial.objects.select_for_update(), pk=pk, enrollment=None, state="joined")
    form = TrialEnrollmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        code = form.cleaned_data["code"]
        start = form.cleaned_data["start"]
        student, created = Student.objects.get_or_create(code=code, defaults={"name": t.name})
        if student.name.casefold() != t.name.casefold():
            form.add_error("code", "Kod boshqa ismga tegishli.")
        else:
            entry = (
                Enrollment.objects.filter(student=student, group=t.group)
                .filter(Q(end=None) | Q(end__gte=start))
                .first()
            )
            if not entry:
                entry = Enrollment.objects.create(student=student, group=t.group, start=start)
            if Trial.objects.filter(enrollment=entry).exists():
                form.add_error("code", "Avval boshqa sinov darsiga bog‘langan.")
            else:
                t.enrollment = entry
                t.save()
                audit(request.user, "Sinovdan kursga", entry)
                return redirect("student", pk=student.pk)
    return render(
        request, "form.html", dict(form=form, heading=f"{t.name} · {t.group}", back="trials")
    )


@academic
def missed(request):
    groups = visible_groups(request.user)
    rows = (
        Attendance.objects.filter(
            lesson__state="done", lesson__group__in=groups, status__in=["absent", "excused"]
        )
        .select_related("lesson__group", "enrollment__student")
        .order_by("-lesson__day", "-lesson__start")
    )
    state = request.GET.get("state", "")
    if state == "planned":
        rows = rows.filter(makeup_day__isnull=False, made_up=False)
    elif state == "done":
        rows = rows.filter(made_up=True)
    elif state == "new":
        rows = rows.filter(makeup_day=None)
    if request.GET.get("group", "").isdecimal():
        rows = rows.filter(lesson__group_id=request.GET["group"])
    return render(
        request,
        "teacher/missed.html",
        dict(rows=rows, groups=groups, selected=request.GET.get("group")),
    )


@allow("teacher", "admin")
@require_POST
@transaction.atomic
def makeup(request, pk):
    mark = get_object_or_404(
        Attendance.objects.select_for_update(),
        pk=pk,
        lesson__group__in=visible_groups(request.user),
        lesson__state="done",
        status__in=["absent", "excused"],
    )
    if request.POST.get("action") == "cancel":
        mark.makeup_day = mark.makeup_time = None
        mark.made_up = False
    else:
        try:
            mark.makeup_day = datetime.strptime(request.POST.get("day", ""), "%Y-%m-%d").date()
            mark.makeup_time = time.fromisoformat(request.POST.get("time", ""))
            mark.made_up = "complete" in request.POST
            if mark.makeup_day < mark.lesson.day or (
                mark.made_up and mark.makeup_day > timezone.localdate()
            ):
                raise ValueError
        except ValueError:
            messages.error(request, "Qayta dars sanasi yoki vaqtini tekshiring.")
            return redirect("missed")
    mark.save()
    audit(request.user, "Qayta dars", f"{mark.enrollment} · {mark.makeup_day} · {mark.made_up}")
    return redirect("missed")


@allow("teacher")
@transaction.atomic
def recommend(request, pk):
    entry = get_object_or_404(
        Enrollment.objects.select_for_update().on(timezone.localdate()),
        pk=pk,
        group__teacher=request.user,
        group__active=True,
    )
    form = RecommendationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item, created = Recommendation.objects.get_or_create(
            enrollment=entry,
            state="pending",
            defaults={"teacher": request.user, "reason": form.cleaned_data["reason"]},
        )
        if created:
            audit(request.user, "Chegirmaga tavsiya", entry)
            notify_role(
                "director", "A’lochilikka tavsiya", str(entry), reverse("discounts"), entry.group
            )
        messages.success(
            request,
            "Tavsiya rahbar ko‘rib chiqishi uchun yuborildi."
            if created
            else "Tavsiya allaqachon yuborilgan.",
        )
        return redirect("members", pk=entry.group_id)
    return render(
        request,
        "form.html",
        dict(form=form, heading=f"{entry.student.name} · Chegirmaga tavsiya", back="groups"),
    )


@allow("director")
@transaction.atomic
def decide(request, pk):
    item = get_object_or_404(Recommendation.objects.select_for_update(), pk=pk, state="pending")
    form = DecisionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        item.state = data["action"]
        item.decision = data["note"]
        if item.state == "approved":
            item.discount = Discount.objects.create(
                enrollment=item.enrollment,
                kind="study",
                note=item.reason,
                start=data["start"],
                end=data["end"],
                percent=data["percent"],
                approved_by=request.user,
            )
        item.save()
        audit(request.user, "Tavsiya · " + item.get_state_display(), item.enrollment)
        notify(
            item.teacher,
            "Tavsiya · " + item.get_state_display(),
            f"{item.enrollment} · {item.decision}",
            reverse("members", args=[item.enrollment.group_id]),
            item.enrollment.group,
        )
        messages.success(
            request, "Qaror saqlandi. Tasdiqlangan imtiyoz yangi hisoblarga qo‘llanadi."
        )
        return redirect("discounts")
    return render(request, "teacher/decision.html", dict(form=form, item=item))


@academic
def reports(request):
    month = parse_day(request.GET.get("month"), True)
    groups = visible_groups(request.user)
    lessons = Lesson.objects.filter(
        group__in=groups, state="done", day__range=(month, end_of_month(month))
    )
    selected = request.GET.get("group", "")
    if selected.isdecimal():
        lessons = lessons.filter(group_id=selected)
    marks = Attendance.objects.filter(lesson__in=lessons)
    by_group = (
        lessons.values("group__name")
        .annotate(
            n=Count("pk", distinct=True),
            total=Count("marks"),
            present=Count("marks", filter=Q(marks__status__in=["late", "present"])),
        )
        .order_by("group__name")
    )
    for row in by_group:
        row["rate"] = round(row["present"] * 100 / row["total"]) if row["total"] else 0
    return render(
        request,
        "teacher/reports.html",
        dict(
            month=month,
            groups=groups,
            selected=selected,
            by_group=by_group,
            stats=stats(marks),
            lessons=lessons.select_related("group").order_by("-day", "-start"),
        ),
    )


@academic
def inbox(request):
    r = roles(request.user)
    if "teacher" in r:
        reminders(
            request.user,
            lessons_for(request.user, timezone.localdate()).filter(group__teacher=request.user),
        )
    rows = inbox_for(request.user, bool(r & {"admin", "director"}))
    if request.method == "POST":
        rows.filter(read=False).update(read=True)
        return redirect("inbox")
    return render(request, "teacher/inbox.html", dict(rows=rows[:150]))


def profile(request):
    change = request.POST.get("action") == "password"
    profile = ProfileForm(
        request.POST if request.method == "POST" and not change else None, instance=request.user
    )
    password = PasswordChangeForm(request.user, request.POST if change else None)
    if request.method == "POST":
        form = password if change else profile
        if form.is_valid():
            form.save()
            if change:
                update_session_auth_hash(request, request.user)
            audit(
                request.user, "Parol yangilandi" if change else "Profil yangilandi", request.user.pk
            )
            messages.success(request, "O‘zgarishlar saqlandi.")
            return redirect("profile")
    return render(request, "teacher/profile.html", dict(profile=profile, password=password))


def salary_for(teacher, month):
    rate = teacher.rates.filter(month__lte=month).order_by("-month").first()
    period = (month, end_of_month(month))
    lessons = Lesson.objects.filter(instructor=teacher, state="done", day__range=period)
    result = dict(person=teacher, rate=rate, lessons=lessons.count(), amount=None)
    if rate:
        if rate.mode == "lesson":
            amount = rate.rate * result["lessons"]
        else:
            revenue = (
                Allocation.objects.filter(
                    bill__instructor=teacher, payment__status="approved", payment__day__range=period
                ).aggregate(total=Sum("amount"))["total"]
                or 0
            )
            amount = rate.rate * revenue / 100
        result["amount"] = amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return result


@allow("teacher", "director")
def salaries(request):
    month = parse_day(request.GET.get("month"), True)
    director = "director" in roles(request.user)
    staff = (
        User.objects.filter(groups__name=ROLES["teacher"]).order_by("first_name")
        if director
        else [request.user]
    )
    form = RateForm(initial={"month": month.strftime("%Y-%m")}) if director else None
    if request.method == "POST":
        if not director:
            raise PermissionDenied
        teacher_id = request.POST.get("teacher", "")
        teacher = get_object_or_404(staff, pk=teacher_id if teacher_id.isdecimal() else 0)
        selected = parse_day(request.POST.get("month"), True)
        old = PayRate.objects.filter(teacher=teacher, month=selected).first()
        form = RateForm(request.POST, instance=old)
        if form.is_valid():
            item = form.save()
            audit(
                request.user,
                "Maosh stavkasi",
                f"{teacher} · {item.month} · {item.mode} · {item.rate}",
            )
            messages.success(request, "Stavka saqlandi.")
            return redirect(reverse("salaries") + f"?month={item.month:%Y-%m}")
    return render(
        request,
        "teacher/salaries.html",
        dict(month=month, rows=[salary_for(t, month) for t in staff], form=form),
    )
