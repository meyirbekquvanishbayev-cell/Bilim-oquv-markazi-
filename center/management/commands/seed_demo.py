import random
import secrets
from datetime import time, timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from center.access import ROLES
from center.models import (
    SUBJECTS,
    Allocation,
    Attendance,
    CourseGroup,
    Discount,
    Enrollment,
    Guardian,
    Lesson,
    Payment,
    Student,
)
from center.services import bill_query, make_bills


class Command(BaseCommand):
    help = "Bo‘sh mahalliy bazaga sun’iy namuna yozuvlarini kiritish"

    @transaction.atomic
    def handle(self, **kwargs):
        if not settings.DEMO or User.objects.exists() or CourseGroup.objects.exists():
            raise CommandError("Faqat bo‘sh bazada va BILIM_DEMO=1 bilan ishlaydi.")
        password = secrets.token_urlsafe(9)

        def user(login, name, *roles):
            first, last = name.split()
            u = User.objects.create_user(login, password=password, first_name=first, last_name=last)
            u.groups.set([Group.objects.get_or_create(name=ROLES[r])[0] for r in roles])
            return u

        admin = user("admin", "Dilshod Karimov", "admin", "cash", "director", "check")
        user("kassir", "Madina Asqarova", "cash")
        user("rahbar", "Shahnoza Aliyeva", "director")
        user("tekshiruvchi", "Akbar Sattorov", "check")
        teachers = [
            user("ustoz", "Aziza Rahimova", "teacher"),
            user("matematika", "Bobur Usmonov", "teacher"),
            user("it", "Javohir Yunusov", "teacher"),
        ]
        today = timezone.localdate()
        month = today.replace(day=1)
        start = (today - timedelta(days=60)).replace(day=1)
        rng = random.Random(12)
        names = "Aziz Malika Temur Mohira Sarvar Dilnoza Hasan Aziza Asad Lola Sardor Rayhona Jamol Nigora Ali Sevara Jasur Zilola Anvar Laylo Rustam Madina Abror Zebo Miron Shahnoza Kamol Munisa Alisher Gulnoza Akbar Marjona".split()
        surnames = "Karimov Azizov Umarov Ergashev Ismoilov Sobirov Aliyev Xolmatov Rahimov Salimov Mirzayev Aripov Tursunov Abdullayev Usmonov Hamidov".split()
        people = [
            f"{first} {last}{'a' if idx % 2 else ''}"
            for idx, first in enumerate(names)
            for last in surnames
        ]
        rng.shuffle(people)
        for i in range(12):
            j = i % 3
            days = [
                str(n)
                for n in range(7)
                if (n - today.weekday()) % 7 in ([0, 2, 4] if i < 6 else [1, 3, 5])
            ]
            g = CourseGroup.objects.create(
                name=["ENG", "MAT", "IT"][j] + f"-{i // 3 + 1:02}",
                subject=SUBJECTS[j][0],
                teacher=teachers[j],
                days=days,
                start=time(9 + (i % 6) * 2, 0),
                fee=[500000, 420000, 600000][j],
                due_day=5,
            )
            enrollments = []
            for idx in range(12):
                k = i * 12 + idx
                s = Student.objects.create(name=people[k], code=f"B{k + 1:03}")
                if idx != 1:
                    guardian = Guardian.objects.create(
                        name="Ota-ona " + s.code, phone=f"+99800000{k:04}"
                    )
                s.guardians.add(guardian)
                e = Enrollment.objects.create(group=g, student=s, start=start)
                enrollments.append(e)
                if idx in [1, 7]:
                    Discount.objects.create(
                        enrollment=e,
                        start=start,
                        end=month,
                        percent=10 if idx == 1 else 15,
                        kind="family" if idx == 1 else "study",
                        note="Bir oiladan" if idx == 1 else "Test 96%",
                        approved_by=admin,
                    )
            for diff in range(13, -1, -1):
                day = today - timedelta(days=diff)
                if str(day.weekday()) not in days:
                    continue
                done = bool(diff or i < 3)
                lesson = Lesson.objects.create(
                    group=g,
                    day=day,
                    start=g.start,
                    state="done" if done else "new",
                    instructor=g.teacher if done else None,
                )
                if done:
                    ratio = [0.88, 0.78, 0.90, 0.85, 0.92, 0.81, 0.94][diff % 7]
                    Attendance.objects.bulk_create(
                        [
                            Attendance(
                                lesson=lesson,
                                enrollment=e,
                                revision=1,
                                status=rng.choice(["present"] * 12 + ["late"])
                                if rng.random() < ratio
                                else rng.choice(["absent", "excused"]),
                            )
                            for e in enrollments
                        ]
                    )
        make_bills(month)
        for i, b in enumerate(bill_query()):
            if i % 10 == 0 and i % 30 != 0:
                continue
            amount = b.amount // 2 if i % 5 == 1 else b.amount
            p = Payment.objects.create(
                reference=f"D-{i + 1:04}",
                creator=admin,
                method=rng.choice(["cash", "bank", "card"]),
                day=month + timedelta(days=rng.randrange(today.day)),
                amount=amount,
                status="approved" if i % 30 else "pending",
                reviewer=admin if i % 30 else None,
            )
            Allocation.objects.create(payment=p, bill=b, amount=amount)
        self.stdout.write(
            "Demo loginlar: admin, ustoz, kassir, rahbar, tekshiruvchi. Parol: " + password
        )
