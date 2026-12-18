from datetime import time, timedelta

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .access import ROLES
from .models import (
    Attendance,
    Bill,
    CourseGroup,
    Enrollment,
    Lesson,
    Pause,
    Payment,
    Recommendation,
    StaffNotice,
    Student,
    Trial,
)
from .services import decide_payment, enter_payment, make_bills, roster
from .teaching import salary_for


def url(view, obj):
    return reverse(view, args=[obj.pk])


class TeachingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.day = timezone.localdate()
        cls.month = cls.day.replace(day=1)
        cls.teacher = User.objects.create_user("teacher")
        cls.other = User.objects.create_user("other")
        cls.director = User.objects.create_user("director")
        cls.admin = User.objects.create_user("admin")
        for key, users in [
            ("teacher", [cls.teacher, cls.other]),
            ("director", [cls.director]),
            ("admin", [cls.admin]),
        ]:
            Group.objects.create(name=ROLES[key]).user_set.set(users)
        cls.g = CourseGroup.objects.create(
            subject="en",
            name="English",
            teacher=cls.teacher,
            start=time(11),
            days=[str(cls.day.weekday())],
            room="201",
            duration=90,
            fee=500000,
        )
        cls.student = Student.objects.create(name="Ali", code="1")
        cls.e = Enrollment.objects.create(
            group=cls.g, student=cls.student, start=cls.month - timedelta(days=30)
        )
        cls.lesson = Lesson.objects.create(group=cls.g, start=cls.g.start, day=cls.day)

    def setUp(self):
        self.client.force_login(self.teacher)

    def mark(self, lesson, status="absent", **extra):
        return self.client.post(
            url("attendance", lesson),
            {"version": "0", f"mark_{self.e.pk}": status, "action": "done", **extra},
        )

    def test_pages(self):
        self.assertRedirects(self.client.get("/"), reverse("teacher_home"))
        for name in (
            "teacher_home",
            "timetable",
            "groups",
            "trials",
            "trial_add",
            "missed",
            "reports",
            "inbox",
            "profile",
            "salaries",
        ):
            with self.subTest(name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        for name, obj in [("pause", self.e), ("recommend", self.e), ("members", self.g)]:
            self.assertEqual(self.client.get(url(name, obj)).status_code, 200)
        self.assertContains(self.client.get(reverse("timetable")), "12:30")
        self.assertTrue(
            StaffNotice.objects.filter(recipient=self.teacher, title="Yangi o‘quvchi").exists()
        )
        self.client.post(reverse("inbox"))
        self.assertFalse(self.teacher.inbox.filter(read=False).exists())

    def test_isolation(self):
        self.mark(self.lesson)
        self.client.force_login(self.other)
        for name, obj in [
            ("pause", self.e),
            ("recommend", self.e),
            ("members", self.g),
            ("makeup", Attendance.objects.get()),
        ]:
            self.assertEqual(self.client.post(url(name, obj), {}).status_code, 404)
        self.assertNotContains(self.client.get(reverse("missed")), "Ali")
        self.assertNotContains(self.client.get(reverse("reports")), "English")
        self.assertEqual(
            self.client.post(reverse("salaries"), {"teacher": self.other.pk}).status_code, 403
        )
        self.assertEqual(self.client.get(reverse("payments")).status_code, 403)
        self.client.post(
            reverse("trial_add"), {"group": self.g.pk, "name": "Begona", "day": self.day}
        )
        self.assertFalse(Trial.objects.exists())

    def test_pause_and_return(self):
        self.client.post(
            url("pause", self.e),
            {"start": self.day, "end": self.day + timedelta(days=4), "note": "Safar"},
        )
        self.assertEqual(roster(self.lesson), [])
        make_bills(self.month)
        self.assertTrue(Bill.objects.get().review)
        self.client.post(url("resume", Pause.objects.get()))
        self.assertEqual(roster(self.lesson), [self.e])

    def test_trial_conversion(self):
        self.client.post(reverse("trial_add"), dict(group=self.g.id, name="Malika", day=self.day))
        trial = Trial.objects.get()
        self.client.post(url("trial_result", trial), {"state": "joined"})
        self.assertEqual(self.client.get(url("trial_join", trial)).status_code, 403)
        self.client.force_login(self.admin)
        self.client.post(url("trial_join", trial), dict(code="ABC", start=self.day))
        trial.refresh_from_db()
        self.assertEqual(trial.enrollment.student.name, "Malika")
        self.assertEqual(
            self.client.post(
                url("trial_join", trial), dict(code="ABC", start=self.day)
            ).status_code,
            404,
        )

    def test_recommend_and_decide(self):
        for _ in range(2):
            self.client.post(url("recommend", self.e), {"reason": "Test 95"})
        r = Recommendation.objects.get()
        self.assertEqual(self.client.get(url("decide", r)).status_code, 403)
        self.client.force_login(self.director)
        self.assertContains(self.client.get(reverse("discounts")), "Test 95")
        self.client.post(
            url("decide", r), dict(action="approved", start="2031-01", end="2031-02", percent="15")
        )
        r.refresh_from_db()
        self.assertEqual(r.discount.approved_by, self.director)
        self.assertEqual(r.discount.percent, 15)

    def test_streak_and_correction(self):
        for i in (3, 2, 1):
            self.mark(
                Lesson.objects.create(
                    group=self.g, day=self.day - timedelta(days=i), start=time(11)
                )
            )
        alerts = self.admin.inbox.filter(key__startswith="streak")
        self.assertEqual(alerts.count(), 1)
        self.mark(self.lesson, topic="Verbs")
        self.assertEqual(alerts.count(), 1)
        self.assertContains(self.client.get(reverse("reports")), "Verbs")
        mark = Attendance.objects.get(lesson=self.lesson)
        self.client.post(url("makeup", mark), {"day": self.day, "time": "12:15", "complete": "on"})
        mark.refresh_from_db()
        self.assertTrue(mark.made_up)
        self.assertContains(self.client.get(reverse("missed")), "Qayta o‘tildi")
        self.mark(self.lesson, "late", version="1", reason="Kech keldi")
        self.assertFalse(alerts.exists())
        mark.refresh_from_db()
        self.assertIsNone(mark.makeup_day)

    def test_payroll(self):
        self.mark(self.lesson, "present")
        make_bills(self.month)
        bill = Bill.objects.get()
        self.assertIsNone(salary_for(self.teacher, self.month)["amount"])
        self.client.force_login(self.director)
        data = dict(
            teacher=self.teacher.pk, month=self.month.strftime("%Y-%m"), mode="lesson", rate=100000
        )
        self.client.post(reverse("salaries"), data)
        self.assertEqual(salary_for(self.teacher, self.month)["amount"], 100000)
        self.client.post(reverse("salaries"), {**data, "mode": "percent", "rate": 25})
        pay = Payment(reference="1", method="cash", amount=200000)
        enter_payment(pay, self.admin, {bill.pk: pay.amount})
        self.assertEqual(salary_for(self.teacher, self.month)["amount"], 0)
        decide_payment(pay.pk, self.admin, "approved", "")
        self.g.teacher = self.other
        self.g.save()
        self.assertEqual(salary_for(self.teacher, self.month)["amount"], 50000)
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse("salaries")), "50 000")
        decide_payment(pay.pk, self.admin, "void", "Xato")
        self.assertEqual(salary_for(self.teacher, self.month)["amount"], 0)

    def test_teacher_profile_and_password(self):
        self.teacher.set_password("Fixture_5643")
        self.teacher.save()
        self.client.force_login(self.teacher)
        self.client.post(
            reverse("profile"),
            {
                "action": "profile",
                "first_name": "Aziza",
                "last_name": "Karimova",
                "email": "aziza@example.org",
                "is_superuser": "1",
            },
        )
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.is_superuser)
        self.assertEqual(self.teacher.first_name, "Aziza")
        response = self.client.post(
            reverse("profile"),
            {
                "action": "password",
                "old_password": "Fixture_5643",
                "new_password1": "Temp-password_8842",
                "new_password2": "Temp-password_8842",
            },
        )
        self.assertRedirects(response, reverse("profile"))
        self.teacher.refresh_from_db()
        self.assertTrue(self.teacher.check_password("Temp-password_8842"))

    def test_group_room_and_notice(self):
        self.g.room = "B-2"
        self.g.save()
        self.assertContains(self.client.get(reverse("inbox")), "B-2")
        self.assertContains(self.client.get(reverse("timetable")), "B-2")
        self.assertEqual(self.teacher.inbox.filter(key__startswith="lesson-").count(), 1)
        self.mark(self.lesson, "present")
        self.assertFalse(self.teacher.inbox.filter(key__startswith="lesson-", read=False).exists())
