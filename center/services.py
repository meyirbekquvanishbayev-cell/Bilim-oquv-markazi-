from calendar import monthrange
from datetime import date

from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone

from .access import audit
from .events import check_absences
from .models import (
    MARKS,
    Allocation,
    Attendance,
    Bill,
    CourseGroup,
    Discount,
    Enrollment,
    Lesson,
    Notification,
    Pause,
    Payment,
    StaffNotice,
)


def parse_day(value, month=False):
    fallback = timezone.localdate()
    try:
        d = date.fromisoformat(value + "-01" if month else value)
        if d.year < 2000 or d.year > 2100:
            raise ValueError
        return d
    except (TypeError, ValueError):
        return fallback.replace(day=1) if month else fallback


def end_of_month(month):
    return month.replace(day=monthrange(month.year, month.month)[1])


def schedule(day):
    for g in CourseGroup.objects.filter(active=True):
        if str(day.weekday()) in g.days:
            Lesson.objects.get_or_create(day=day, group=g, start=g.start)


def roster(lesson):
    enrolled = Enrollment.objects.filter(group=lesson.group).select_related("student")
    record = {m.enrollment_id: m for m in lesson.marks.all()}
    if lesson.state == "done":
        enrolled = enrolled.filter(pk__in=record)
    else:
        enrolled = enrolled.attending(lesson.day)
    rows = list(enrolled.order_by("student__name"))
    for row in rows:
        row.mark = record.get(row.pk)
    return rows


def queue_notices(mark, old):
    lesson = mark.lesson
    student = mark.enrollment.student
    for parent in list(student.guardians.all()) or [None]:
        chat = parent.chat if parent else None
        sent = (
            old
            and Notification.objects.filter(
                mark=mark, guardian=parent, chat=chat, status="sent"
            ).exists()
        )
        head = "Davomat tuzatildi" if sent else "Davomat"
        body = (
            f"Bilim • {head}\n{lesson.day:%d.%m.%Y}, {lesson.start:%H:%M} • {lesson.group}\n"
            f"{student.name} — {mark.get_status_display()}"
        )
        Notification.objects.create(
            mark=mark,
            guardian=parent,
            chat=chat,
            body=body,
            revision=mark.revision,
            status="pending" if chat else "unlinked",
        )


@transaction.atomic
def record_attendance(lesson_id, user, data):
    lesson = Lesson.objects.select_for_update().get(pk=lesson_id)
    if str(lesson.version) != data.get("version"):
        raise ValueError("Ro‘yxat yangilangan. Sahifani qayta oching.")
    action = data.get("action")
    final = lesson.state == "done"
    reason = data.get("reason", "").strip()[:240]
    if (
        lesson.state == "cancel"
        or action not in ("done", "draft", "cancel")
        or (final and action != "done")
    ):
        raise ValueError("Bu dars holatini o‘zgartirib bo‘lmaydi.")
    if action == "done" and lesson.day > timezone.localdate():
        raise ValueError("Kelgusi darsni tasdiqlab bo‘lmaydi.")
    rows = roster(lesson)
    if action == "done" and not rows:
        raise ValueError("Guruhda o‘quvchi yo‘q.")
    topic = data.get("topic", lesson.topic).strip()
    if len(topic) > 240:
        raise ValueError("Mavzu 240 belgidan oshmasligi kerak.")
    changes = []
    if topic != lesson.topic:
        changes.append(f"Mavzu: {lesson.topic} → {topic}")
        lesson.topic = topic
    changed_students = []
    if action != "cancel":
        for row in rows:
            status = data.get(f"mark_{row.pk}", "")
            if not status and action == "draft":
                continue
            if status not in dict(MARKS):
                raise ValueError("Har bir o‘quvchining holatini belgilang.")
            old = row.mark.status if row.mark else ""
            if final and old == status:
                continue
            if final and not reason:
                raise ValueError("Tuzatish sababini kiriting.")
            mark = row.mark or Attendance(lesson=lesson, enrollment=row)
            if status in ("present", "late"):
                mark.makeup_day = mark.makeup_time = None
                mark.made_up = False
            mark.status = status
            mark.revision += 1
            mark.save()
            if action == "done":
                Notification.objects.filter(mark=mark, status__in=["pending", "unlinked"]).update(
                    status="obsolete"
                )
                queue_notices(mark, old)
                changed_students.append(row)
            changes.append(f"{row.student.code}: {old} → {status}")
        if final and not changes:
            return
        if action == "done":
            lesson.marks.exclude(enrollment_id__in=[e.pk for e in rows]).delete()
    if not final and action == "done":
        lesson.instructor = lesson.group.teacher
    lesson.state = action
    lesson.version += 1
    lesson.save()
    if action in ("done", "cancel"):
        StaffNotice.objects.filter(key=f"lesson-{lesson.pk}").update(read=True)
    for row in changed_students:
        check_absences(row)
    audit(
        user,
        "Davomat · " + lesson.get_state_display(),
        f"{lesson.group} {lesson.day} {lesson.start} {reason} " + ", ".join(changes),
    )


@transaction.atomic
def make_bills(month):
    last = end_of_month(month)
    enrolled = (
        Enrollment.objects.during(month, last).filter(group__active=True).select_related("group")
    )
    discounts = Discount.objects.filter(
        start__lte=month, end__gte=month, approved_by__isnull=False
    ).order_by("-percent", "pk")
    paused = set(
        Pause.objects.filter(start__lte=last, end__gte=month).values_list(
            "enrollment_id", flat=True
        )
    )
    count = 0
    for e in enrolled.prefetch_related(
        Prefetch("discounts", queryset=discounts, to_attr="eligible")
    ):
        d = e.eligible[0] if e.eligible else None
        fee = e.group.fee
        _, created = Bill.objects.get_or_create(
            enrollment=e,
            month=month,
            defaults={
                "price": fee,
                "instructor": e.group.teacher,
                "due": month.replace(day=min(last.day, e.group.due_day)),
                "discount": (fee * d.percent + 50) // 100 if d else 0,
                "reason": f"{d.get_kind_display()} · {d.percent}% · {d.note}" if d else "",
                "review": e.pk in paused or e.start > month or bool(e.end and e.end < last),
            },
        )
        count += created
    return count


def bill_query():
    return (
        Bill.objects.select_related("enrollment__student", "enrollment__group")
        .prefetch_related(
            Prefetch("allocations", queryset=Allocation.objects.select_related("payment"))
        )
        .order_by("enrollment__student__name", "month", "id")
    )


def validate_parts(bills, parts, total):
    if len(bills) != len(parts) or not bills or sum(parts.values()) != total:
        raise ValueError("Hisoblarga ajratilgan summalar jami to‘lovga teng bo‘lishi kerak.")
    if len({b.enrollment.student_id for b in bills}) != 1:
        raise ValueError("Bitta to‘lov faqat bitta o‘quvchiga tegishli bo‘ladi.")
    for b in bills:
        if b.review or parts[b.pk] <= 0 or parts[b.pk] > b.balance:
            raise ValueError("Summani va hisob qoldig‘ini tekshiring.")


@transaction.atomic
def enter_payment(payment, user, parts):
    bills = list(Bill.objects.select_for_update().filter(pk__in=parts).order_by("pk"))
    validate_parts(bills, parts, payment.amount)
    payment.creator = user
    payment.save()
    for bill in bills:
        Allocation.objects.create(payment=payment, bill=bill, amount=parts[bill.pk])
    audit(user, "To‘lov kiritildi", f"{payment.reference} · {payment.amount} so‘m")


@transaction.atomic
def decide_payment(pk, user, action, note):
    payment = Payment.objects.select_for_update().get(pk=pk)
    targets = {"pending": ("approved", "rejected"), "approved": ("void",)}
    if action not in targets.get(payment.status, ()):
        raise ValueError("To‘lov holati allaqachon o‘zgargan.")
    if action != "approved" and not note:
        raise ValueError("Sababni yozing.")
    parts = dict(payment.allocations.values_list("bill_id", "amount"))
    bills = list(Bill.objects.select_for_update().filter(pk__in=parts).order_by("pk"))
    if action == "approved":
        validate_parts(bills, parts, payment.amount)
    payment.status, payment.reviewer, payment.note = action, user, note[:240]
    payment.save()
    audit(
        user,
        "To‘lov · " + payment.get_status_display(),
        f"{payment.reference} · {payment.amount} · {payment.note}",
    )
