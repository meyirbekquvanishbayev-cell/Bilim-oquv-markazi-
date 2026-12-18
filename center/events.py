from django.contrib.auth.models import User
from django.db.models import Q
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone

from .access import ROLES
from .models import Attendance, CourseGroup, Enrollment, StaffNotice


def notify(user, title, body, link, group=None, key=None):
    data = dict(title=title, body=body, link=link, group=group)
    if key:
        return StaffNotice.objects.get_or_create(recipient=user, key=key, defaults=data)
    return StaffNotice.objects.create(recipient=user, **data)


def notify_role(role, *args, **kwargs):
    users = User.objects.filter(
        Q(groups__name=ROLES[role]) | Q(is_superuser=True), is_active=True
    ).distinct()
    for user in users:
        notify(user, *args, **kwargs)


def inbox_for(user, overview):
    qs = StaffNotice.objects.filter(recipient=user)
    if not overview:
        qs = qs.filter(Q(group=None) | Q(group__teacher=user))
    return qs


@receiver(post_save, sender=Enrollment)
def enrollment_change(sender, instance, created, raw, **kwargs):
    if not raw and created:
        notify(
            instance.group.teacher,
            "Yangi o‘quvchi",
            f"{instance.student.name} · {instance.group}",
            reverse("members", args=[instance.group_id]),
            group=instance.group,
        )


@receiver(pre_save, sender=CourseGroup)
def old_group(sender, instance, raw, **kwargs):
    if not raw and instance.pk:
        instance._prior = CourseGroup.objects.filter(pk=instance.pk).first()


@receiver(post_save, sender=CourseGroup)
def group_change(sender, instance, created, raw, **kwargs):
    old = getattr(instance, "_prior", None)
    if raw:
        return
    if old and old.teacher_id != instance.teacher_id:
        notify(
            old.teacher,
            "Guruh o‘zgardi",
            f"{old.name} boshqa o‘qituvchiga o‘tkazildi.",
            reverse("groups"),
        )
    keys = ("name", "teacher_id", "active", "days", "start", "room", "duration")
    if created or (old and any(getattr(old, k) != getattr(instance, k) for k in keys)):
        body = f"{instance.name} · {instance.schedule} · {instance.start:%H:%M}"
        if instance.room:
            body += " · " + instance.room
        notify(
            instance.teacher,
            "Yangi guruh" if created else "Guruh o‘zgardi",
            body if instance.active else f"{instance.name} arxivga o‘tkazildi.",
            reverse("groups"),
            group=instance,
        )


def reminders(teacher, lessons):
    for lesson in lessons:
        if lesson.state in ("new", "draft") and lesson.day == timezone.localdate():
            notify(
                teacher,
                "Bugungi dars",
                f"{lesson.group} · {lesson.start:%H:%M} · {lesson.group.room or 'Xona belgilanmagan'}",
                reverse("attendance", args=[lesson.pk]),
                lesson.group,
                key=f"lesson-{lesson.pk}",
            )


def check_absences(enrollment):
    # A run is identified by the first missed lesson, not by the number of saves.
    rows = Attendance.objects.filter(enrollment=enrollment, lesson__state="done").order_by(
        "-lesson__day", "-lesson__start"
    )
    missed = []
    for pk, status in rows.values_list("id", "status"):
        if status not in ("absent", "excused"):
            break
        missed.append(pk)
    prefix = f"streak-{enrollment.id}-"
    alerts = StaffNotice.objects.filter(key__startswith=prefix)
    if len(missed) < 3:
        alerts.delete()
        return
    key = prefix + str(missed[-1])
    alerts.exclude(key=key).delete()
    notify_role(
        "admin",
        "Ketma-ket 3 dars qoldirildi",
        f"{enrollment.student.name} · {enrollment.group}. Ota-ona bilan bog‘laning.",
        reverse("student", args=[enrollment.student_id]),
        enrollment.group,
        key=key,
    )
