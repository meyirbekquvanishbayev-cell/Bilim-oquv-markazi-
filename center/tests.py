from datetime import time, timedelta
from io import BytesIO

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from .access import ROLES
from .models import (
    Attendance,
    Bill,
    CourseGroup,
    Discount,
    Enrollment,
    Guardian,
    Lesson,
    Notification,
    Payment,
    Student,
)
from .services import decide_payment, enter_payment, make_bills
from .sheets import HEADER, workbook
from .telegram import accept_start, deliver, digest


class CenterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.month = cls.today.replace(day=1)
        cls.manager = User.objects.create_superuser("owner")
        cls.teacher = User.objects.create_user("testteacher")
        cls.teacher.groups.add(Group.objects.create(name=ROLES["teacher"]))
        cls.group = CourseGroup.objects.create(
            name="IT-01",
            days=["0", "1"],
            teacher=cls.teacher,
            subject="it",
            start=time(9),
            fee=500000,
        )
        cls.lesson = Lesson.objects.create(group=cls.group, day=cls.today, start=time(9))
        cls.s = Student.objects.create(code="001", name="Sinov")
        cls.parent = Guardian.objects.create(name="Ota", phone="1000", chat=123)
        cls.s.guardians.add(cls.parent)
        cls.entry = Enrollment.objects.create(student=cls.s, group=cls.group, start=cls.month)
        cls.discount = Discount.objects.create(
            kind="study",
            percent=15,
            start=cls.month,
            end=cls.month,
            approved_by=cls.manager,
            enrollment=cls.entry,
            note="Test 98",
        )
        make_bills(cls.month)
        cls.bill = Bill.objects.get(enrollment=cls.entry)
        cls.url = reverse("attendance", args=[cls.lesson.id])

    def setUp(self):
        self.client.force_login(self.manager)

    def test_pages(self):
        urls = [
            "home",
            "lessons",
            "students",
            "groups",
            "staff",
            "bills",
            "discounts",
            "pay",
            "payments",
            "notices",
            "journal",
            "upload",
        ]
        paths = [reverse(k) for k in urls] + [
            reverse("add", args=[k])
            for k in ["group", "guardian", "student", "staff", "lesson", "discount"]
        ]
        paths.extend(
            [
                self.url,
                reverse("student", args=[self.s.id]),
                reverse("enroll", args=[self.s.id]),
                reverse("pay") + "?student=" + str(self.s.id),
            ]
        )
        for path in paths:
            with self.subTest(path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_permissions(self):
        self.client.force_login(self.teacher)
        other = CourseGroup.objects.create(
            name="MAT-01", days=[], teacher=self.manager, start=time(11), fee=1
        )
        lesson = Lesson.objects.create(group=other, day=self.today, start=time(11))
        self.assertEqual(self.client.get(reverse("attendance", args=[lesson.pk])).status_code, 404)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        for page in [
            "payments",
            "bills",
            "students",
            "notices",
            "staff",
            "upload",
            "journal",
            "discounts",
        ]:
            self.assertEqual(self.client.get(reverse(page)).status_code, 403)
        self.teacher.is_active = False
        self.teacher.save()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def mark(self, status, version, action="done", reason=""):
        return self.client.post(
            self.url,
            {
                f"mark_{self.entry.pk}": status,
                "action": action,
                "version": str(version),
                "reason": reason,
            },
        )

    def test_draft_confirm_repeat_fix(self):
        self.client.force_login(self.teacher)
        self.mark("absent", 0, "draft")
        self.assertFalse(Notification.objects.exists())
        self.mark("absent", 1)
        self.mark("absent", 2)
        notice = Notification.objects.get()
        self.assertEqual(notice.chat, 123)
        deliver(notice.pk, lambda *args, **kwargs: {"ok": True})
        self.mark("late", 2)
        self.assertEqual(Attendance.objects.get().status, "absent")
        self.mark("late", 2, reason="Kech keldi")
        self.assertEqual(Notification.objects.count(), 2)
        self.assertIn("tuzatildi", Notification.objects.last().body)
        self.mark("absent", 2, reason="old")
        self.assertEqual(Attendance.objects.get().status, "late")

    def test_cancel_unmarked(self):
        self.mark("", 0)
        self.assertFalse(Attendance.objects.exists())
        self.mark("", 0, "cancel")
        self.assertFalse(Notification.objects.exists())

    def test_links(self):
        self.parent.chat = None
        self.parent.invite_hash = digest("once")
        self.parent.expires = timezone.now() + timedelta(minutes=1)
        self.parent.save()
        for kind, chat in [("group", 1), ("private", 2), ("private", 3)]:
            accept_start({"chat": {"id": chat, "type": kind}, "text": "/start once"})
        self.parent.refresh_from_db()
        self.assertEqual(self.parent.pending_chat, 2)
        self.assertIsNone(self.parent.chat)
        self.client.post(reverse("notices"), {"guardian": self.parent.pk, "action": "approve"})
        self.mark("present", 0)
        n = Notification.objects.get()
        self.assertEqual(n.chat, 2)
        self.client.post(reverse("notices"), {"guardian": self.parent.pk, "action": "unlink"})
        deliver(n.pk, lambda *args, **kwargs: self.fail("disconnected"))
        n.refresh_from_db()
        self.assertEqual(n.status, "obsolete")

    def test_blocked(self):
        self.mark("present", 0)
        deliver(Notification.objects.get().pk, lambda *args, **kwargs: {"error_code": 403})
        self.assertEqual(Notification.objects.get().status, "blocked")
        self.assertTrue(Attendance.objects.exists())

    def test_fees(self):
        self.assertEqual(make_bills(self.month), 0)
        self.discount.percent = 50
        self.discount.save()
        make_bills(self.month)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.amount, 425000)
        payment = Payment(reference="X1", method="cash", amount=300000)
        enter_payment(payment, self.manager, {self.bill.pk: 300000})
        self.assertEqual(self.bill.balance, 425000)
        decide_payment(payment.pk, self.manager, "rejected", "Xato")
        self.assertEqual(self.bill.balance, 425000)
        data = {
            "reference": "x2",
            "day": self.today.isoformat(),
            "method": "cash",
            "amount": 300000,
            f"bill_{self.bill.pk}": 300000,
        }
        response = self.client.post(reverse("pay") + f"?student={self.s.pk}", data, follow=True)
        self.assertContains(response, "X2")
        second = Payment.objects.get(reference="X2")
        self.client.post(reverse("review_payment", args=[second.pk]), {"action": "approved"})
        self.assertEqual(self.bill.balance, 125000)
        with self.assertRaises(ValueError):
            decide_payment(second.pk, self.manager, "approved", "")
        self.bill.due = self.today
        self.bill.save()
        self.assertNotContains(
            self.client.get(reverse("bills"), {"state": "late"}), "001</summary>"
        )
        self.bill.due -= timedelta(days=1)
        self.bill.save()
        self.assertContains(self.client.get(reverse("bills"), {"state": "late"}), "001</summary>")
        decide_payment(second.pk, self.manager, "void", "Xato")
        self.assertEqual(self.bill.balance, 425000)

    def test_split(self):
        g = CourseGroup.objects.create(
            name="EN", teacher=self.manager, start=time(14), fee=123000, days=[]
        )
        e = Enrollment.objects.create(group=g, student=self.s, start=self.month)
        make_bills(self.month)
        other = Bill.objects.get(enrollment=e)
        p = Payment(reference="AB", method="cash", amount=430000)
        enter_payment(p, self.manager, {other.pk: 5000, self.bill.pk: 425000})
        decide_payment(p.pk, self.manager, "approved", "")
        self.assertEqual(self.bill.balance, 0)
        self.assertEqual(other.balance, 118000)
        self.assertNotContains(
            self.client.get(reverse("bills"), {"state": "full"}), "001</summary>"
        )

    def test_excel(self):
        row = [
            "009",
            "Anvar",
            "Ota",
            "1022",
            "IT-01",
            str(self.month),
            "500000",
            "",
            "",
            25000,
            "2024-01",
            "2024-01-10",
        ]
        for attempt in range(2):
            file = SimpleUploadedFile("test.xlsx", workbook("test", HEADER, [row]).content)
            response = self.client.post(reverse("upload"), {"file": file})
            self.assertFalse(response.context["errors"])
            self.assertEqual(Student.objects.count(), attempt + 1)
            self.client.post(reverse("upload"), {"confirm": response.context["token"]})
        self.assertEqual(Bill.objects.filter(opening=True).count(), 1)
        self.assertEqual(Student.objects.count(), 2)
        raw = self.client.get(reverse("bills"), {"export": "1", "all": "1", "q": "009"})
        sheet = load_workbook(BytesIO(raw.content)).active
        self.assertEqual(sheet.max_row, 2)
        self.assertEqual(sheet["H2"].value, 25000)

    def test_admin_setup_and_transfer(self):
        data = {
            "first_name": "Asal",
            "last_name": "Valiyeva",
            "username": "teacher2",
            "is_active": "on",
            "permissions": ["teacher"],
            "password": "Testing-sample-938",
        }
        res = self.client.post(reverse("add", args=["staff"]), data)
        self.assertEqual(res.status_code, 302, getattr(res, "context", None))
        t = User.objects.get(username="teacher2")
        self.assertTrue(t.check_password(data["password"]))
        res = self.client.post(
            reverse("add", args=["group"]),
            {
                "name": "EN-05",
                "subject": "en",
                "teacher": t.pk,
                "days": ["1", "3"],
                "start": "12:00",
                "fee": "100000",
                "due_day": "10",
                "active": "on",
            },
        )
        self.assertEqual(res.status_code, 302)
        g = CourseGroup.objects.get(name="EN-05")
        self.assertEqual(g.days, ["1", "3"])
        self.client.post(
            reverse("add", args=["student"]),
            {"code": "004", "name": "Yangi bola", "guardians": [self.parent.pk]},
        )
        student = Student.objects.get(code="004")
        self.assertEqual(student.guardians.get(), self.parent)
        data = {"start": str(self.today), "group": g.pk}
        self.assertEqual(
            self.client.post(reverse("enroll", args=[student.pk]), data).status_code, 302
        )
        self.client.post(reverse("enroll", args=[student.pk]), data)
        self.assertEqual(student.enrollments.count(), 1)
        e = student.enrollments.get()
        self.client.post(reverse("end", args=[student.pk, e.pk]), {"end": str(self.today)})
        e.refresh_from_db()
        self.assertEqual(e.end, self.today)

    def test_discount_approval(self):
        res = self.client.post(
            reverse("add", args=["discount"]),
            {
                "enrollment": self.entry.pk,
                "kind": "family",
                "percent": "25",
                "start": "2030-03",
                "end": "2030-04",
                "note": "2 farzand",
            },
        )
        self.assertEqual(res.status_code, 302)
        d = Discount.objects.get(kind="family")
        self.client.post(reverse("approve_discount", args=[d.pk]))
        make_bills(d.start)
        self.assertEqual(Bill.objects.get(month=d.start).amount, 375000)
        self.assertTrue(self.client.get(reverse("discounts")).status_code == 200)

    def test_two_children(self):
        for n in range(2):
            student = Student.objects.create(name="Bola", code=f"XX{n}")
            g = (
                self.parent
                if not n
                else Guardian.objects.create(name="Boshqa", phone="102", chat=666)
            )
            student.guardians.add(g)
            Enrollment.objects.create(student=student, group=self.group, start=self.today)
        data = {f"mark_{x.pk}": "late" for x in Enrollment.objects.all()}
        self.client.post(self.url, {**data, "version": "0", "action": "done"})
        self.assertEqual(Notification.objects.filter(chat=123).count(), 2)
        self.assertFalse(
            Notification.objects.filter(chat=666, mark__enrollment=self.entry).exists()
        )
        self.assertEqual(
            self.client.get(reverse("discounts")).context["families"].get(), self.parent
        )

    def test_mixed_import_rolls_back(self):
        row = [
            "009",
            "Anvar",
            "Ota",
            "1022",
            "IT-01",
            str(self.month),
            "500000",
            "",
            "",
            25000,
            "2024-01",
            "2024-01-10",
        ]
        file = SimpleUploadedFile("test.xlsx", workbook("test", HEADER, [row, row]).content)
        response = self.client.post(reverse("upload"), {"file": file})
        self.assertTrue(response.context["errors"])
        self.assertEqual(Student.objects.count(), 1)
        self.assertEqual(response.context["token"], "")


class PerformanceSmokeTest(TransactionTestCase):
    """Small local smoke test, isolated from operational data."""

    def test_simultaneous_roll_calls(self):
        from concurrent.futures import ThreadPoolExecutor
        from time import perf_counter

        from django.db import connection, connections
        from django.test import Client

        if connection.vendor != "postgresql":
            self.skipTest("PostgreSQL parallelism")
        today = timezone.localdate()
        teachers = [User.objects.create_user(f"user{i}") for i in range(5)]
        role = Group.objects.create(name=ROLES["teacher"])
        role.user_set.set(teachers)
        calls = []
        for i in range(12):
            teacher = teachers[i % 5]
            group = CourseGroup.objects.create(
                name=f"IT-{i}",
                teacher=teacher,
                start=time(10),
                fee=500000,
                days=[str(today.weekday())],
            )
            lesson = Lesson.objects.create(group=group, day=today, start=time(10))
            data = {"action": "done", "version": "0"}
            for j in range(15):
                student = Student.objects.create(name=f"Bola {i} {j}", code=f"{i}-{j}")
                entry = Enrollment.objects.create(student=student, group=group, start=today)
                data[f"mark_{entry.pk}"] = "present"
            if i < 5:
                calls.append((teacher, lesson, data))

        def run(case):
            teacher, lesson, data = case
            try:
                client = Client()
                client.force_login(teacher)
                timings = []
                for url in (
                    reverse("lessons"),
                    reverse("groups"),
                    reverse("attendance", args=[lesson.pk]),
                    reverse("lessons"),
                ):
                    start = perf_counter()
                    response = client.get(url)
                    timings.append(perf_counter() - start)
                    self.assertEqual(response.status_code, 200)
                start = perf_counter()
                response = client.post(reverse("attendance", args=[lesson.pk]), data)
                timings.append(perf_counter() - start)
                self.assertEqual(response.status_code, 302)
                return timings
            finally:
                connections.close_all()

        with ThreadPoolExecutor(5) as pool:
            timings = sorted(t for case in pool.map(run, calls) for t in case)
        self.assertEqual(Attendance.objects.count(), 75)
        print(f"5 xodim · 25 so‘rov · p95 = {timings[23]:.3f} s")
