from collections import Counter, defaultdict
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import forms
from .access import allow, audit, roles
from .models import (
    MARKS,
    SUBJECTS,
    Attendance,
    Audit,
    CourseGroup,
    Discount,
    Enrollment,
    Guardian,
    Lesson,
    Payment,
    Student,
)
from .services import (
    bill_query,
    parse_day,
    record_attendance,
    roster,
    schedule,
)


def visible_groups(user):
    qs = CourseGroup.objects.select_related("teacher")
    return qs if roles(user) & {"admin", "director"} else qs.filter(teacher=user)


def lessons_for(user, day):
    if day >= timezone.localdate():
        schedule(day)
    return (
        Lesson.objects.filter(day=day, group__in=visible_groups(user))
        .select_related("group__teacher")
        .annotate(
            marked=Count("marks"),
            attended=Count("marks", filter=Q(marks__status__in=["present", "late"])),
        )
        .order_by("start", "group__name")
    )


def home(request):
    r = roles(request.user)
    if not r & {"admin", "director"}:
        if "teacher" in r:
            return redirect("teacher_home")
        if r & {"cash", "check"}:
            return redirect("payments")
        raise PermissionDenied
    day = timezone.localdate()
    month = day.replace(day=1)
    groups = CourseGroup.objects.filter(active=True)
    lessons = list(lessons_for(request.user, day))
    active = Enrollment.objects.attending(day).filter(group__active=True)
    span = 14 if request.GET.get("span") == "14" else 7
    history = Attendance.objects.filter(
        lesson__state="done", lesson__day__range=[day - timedelta(days=span - 1), day]
    )
    stats = defaultdict(Counter)
    for dt, status in history.values_list("lesson__day", "status"):
        stats[dt][status] += 1
    chart = []
    for step in range(span - 1, -1, -1):
        dt = day - timedelta(days=step)
        s = stats[dt]
        total = sum(s.values())
        chart.append(
            {
                "label": dt.strftime("%d.%m"),
                "percent": round(100 * (s["present"] + s["late"]) / total) if total else None,
            }
        )
    data = dict(
        lessons=lessons,
        group_count=groups.count(),
        student_count=active.values("student").distinct().count(),
        chart=chart,
        span=span,
        percent=chart[-1]["percent"],
        attended=stats[day]["present"] + stats[day]["late"],
        recorded=sum(stats[day].values()),
        finished=sum(x.state == "done" for x in lessons),
    )
    if r & {"director", "check", "cash"}:
        bills = bill_query().filter(review=False)
        states = Counter()
        overdue = set()
        debt = 0
        for b in bills:
            if b.month == month:
                states[b.state] += 1
            if b.due < day and b.balance:
                debt += b.balance
                overdue.add(b.enrollment.student_id)
        data.update(
            income=Payment.objects.filter(status="approved", day__range=[month, day]).aggregate(
                s=Sum("amount")
            )["s"]
            or 0,
            debtor_count=len(overdue),
            debt=debt,
            full=states["full"] + states["free"],
            partial=states["partial"],
            unpaid=states["unpaid"],
            total=sum(states.values()),
            pending=Payment.objects.filter(status="pending").count(),
        )
    return render(request, "home.html", data)


@allow("admin", "teacher", "director")
def lessons(request):
    day = parse_day(request.GET.get("date"))
    rows = lessons_for(request.user, day)
    group = request.GET.get("group", "")
    if group.isdecimal():
        rows = rows.filter(group_id=group)
    return render(
        request,
        "lessons.html",
        dict(
            lessons=rows,
            day=day,
            prev=day - timedelta(days=1),
            after=day + timedelta(days=1),
            selected=group,
            groups=visible_groups(request.user),
        ),
    )


@allow("admin", "teacher", "director")
def attendance(request, pk):
    lesson = get_object_or_404(
        Lesson.objects.select_related("group__teacher"),
        pk=pk,
        group__in=visible_groups(request.user),
    )
    r = roles(request.user)
    write = lesson.state != "cancel" and (
        "admin" in r or ("teacher" in r and lesson.group.teacher_id == request.user.id)
    )
    if request.method == "POST":
        if not write:
            raise PermissionDenied
        try:
            record_attendance(pk, request.user, request.POST)
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Davomat saqlandi.")
            return redirect("attendance", pk=pk)
    return render(
        request,
        "attendance.html",
        dict(lesson=lesson, rows=roster(lesson), marks=MARKS, write=write),
    )


@allow("admin", "teacher", "director")
def groups(request):
    rows = visible_groups(request.user).annotate(
        size=Count(
            "enrollments", filter=Q(enrollments__in=Enrollment.objects.on(timezone.localdate()))
        )
    )
    if request.GET.get("subject"):
        rows = rows.filter(subject=request.GET["subject"])
    return render(request, "groups.html", {"groups": rows, "subjects": SUBJECTS})


@allow("admin", "director")
def students(request):
    query = request.GET.get("q", "").strip()
    gid = request.GET.get("group", "")
    qs = Student.objects.prefetch_related("guardians", "enrollments__group")
    if query:
        qs = qs.filter(Q(name__icontains=query) | Q(code__icontains=query))
    if gid.isdecimal():
        qs = qs.filter(
            enrollments__in=Enrollment.objects.on(timezone.localdate()).filter(group_id=gid)
        )
    return render(
        request,
        "students.html",
        dict(students=qs.distinct(), groups=CourseGroup.objects.all(), selected=gid),
    )


@allow("admin", "director")
def student(request, pk):
    obj = get_object_or_404(Student, pk=pk)
    bills = (
        bill_query().filter(enrollment__student=obj)
        if roles(request.user) & {"cash", "director", "check"}
        else []
    )
    return render(
        request,
        "student.html",
        dict(
            student=obj,
            entries=obj.enrollments.select_related("group"),
            bills=bills,
            history=Attendance.objects.filter(enrollment__student=obj, lesson__state="done")
            .select_related("lesson__group")
            .order_by("-lesson__day")[:30],
        ),
    )


FORMS = {
    "student": (forms.StudentForm, "O‘quvchi", "students"),
    "group": (forms.CourseForm, "Guruh", "groups"),
    "guardian": (forms.GuardianForm, "Ota-ona", "notices"),
    "lesson": (forms.LessonForm, "Dars", "lessons"),
    "staff": (forms.StaffForm, "Xodim", "staff"),
    "discount": (forms.DiscountForm, "Chegirma", "discounts"),
}


@allow("admin")
def edit(request, kind, pk=None):
    if kind not in FORMS or (pk and kind in ("discount", "lesson")):
        raise PermissionDenied
    formclass, label, back = FORMS[kind]
    instance = get_object_or_404(formclass._meta.model, pk=pk) if pk else None
    if (
        kind == "staff"
        and instance
        and (instance == request.user or instance.is_superuser or instance.is_staff)
    ):
        raise PermissionDenied
    if kind == "guardian" and instance and instance.chat:
        messages.error(request, "Avval Telegram ulanishini uzing.")
        return redirect("notices")
    form = formclass(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            obj = form.save()
            audit(request.user, label + " saqlandi", f"#{obj.pk} · " + ", ".join(form.changed_data))
        messages.success(request, "Saqlandi.")
        if kind == "student":
            return redirect("student", pk=obj.pk)
        if kind == "lesson":
            return redirect("attendance", pk=obj.pk)
        return redirect(back)
    return render(
        request,
        "form.html",
        dict(
            form=form,
            heading=label + ("ni tahrirlash" if pk else " qo‘shish"),
            back=back,
            kind=kind,
        ),
    )


@allow("admin")
def enroll(request, pk, entry=None):
    student = get_object_or_404(Student, pk=pk)
    obj = (
        get_object_or_404(Enrollment, pk=entry, student=student)
        if entry
        else Enrollment(student=student)
    )
    form = forms.EnrollmentForm(request.POST or None, instance=obj)
    if entry:
        form.fields["group"].disabled = form.fields["start"].disabled = True
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
                audit(request.user, "Guruh a’zoligi", f"{obj} · {obj.start} – {obj.end or '…'}")
            return redirect("student", pk=pk)
        except IntegrityError:
            form.add_error(None, "Guruh a’zoligini tekshiring.")
    return render(request, "form.html", dict(form=form, heading=student.name, back="students"))


@allow("admin")
def staff(request):
    return render(
        request,
        "staff.html",
        {"staff_list": User.objects.prefetch_related("groups").filter(is_superuser=False)},
    )


@allow("director", "admin")
def journal(request):
    return render(
        request,
        "journal.html",
        {"rows": Audit.objects.select_related("actor").order_by("-id")[:200]},
    )


@allow("admin", "director")
def discounts(request):
    rows = Discount.objects.select_related(
        "enrollment__student", "enrollment__group", "approved_by"
    ).order_by("-pk")
    families = Guardian.objects.annotate(
        n=Count(
            "children",
            distinct=True,
            filter=Q(
                children__enrollments__in=Enrollment.objects.on(timezone.localdate()).filter(
                    group__active=True
                )
            ),
        )
    ).filter(n__gt=1)
    from .models import Recommendation

    proposals = Recommendation.objects.filter(state="pending").select_related(
        "teacher", "enrollment__student", "enrollment__group"
    )
    return render(
        request, "discounts.html", dict(rows=rows, families=families, proposals=proposals)
    )


@require_POST
@allow("director")
def approve_discount(request, pk):
    obj = get_object_or_404(Discount, pk=pk, approved_by=None)
    obj.approved_by = request.user
    obj.save()
    audit(request.user, "Chegirma tasdiqlandi", f"{obj.enrollment} · {obj.percent}% · {obj.note}")
    messages.success(request, "Chegirma yangi ochiladigan hisoblarga qo‘llanadi.")
    return redirect("discounts")
