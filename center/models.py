from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

DAYS = ["Du", "Se", "Cho", "Pa", "Ju", "Sha", "Ya"]
SUBJECTS = [("en", "Ingliz tili"), ("math", "Matematika"), ("it", "IT")]
MARKS = [
    ("present", "Keldi"),
    ("late", "Kechikdi"),
    ("absent", "Kelmadi"),
    ("excused", "Sababli kelmadi"),
]


class CourseGroup(models.Model):
    name = models.CharField("Guruh nomi", max_length=50, unique=True)
    subject = models.CharField("Fan", max_length=8, choices=SUBJECTS)
    teacher = models.ForeignKey(User, models.PROTECT, verbose_name="O‘qituvchi")
    room = models.CharField("Xona", max_length=40, blank=True)
    duration = models.PositiveSmallIntegerField(
        "Dars davomiyligi (daqiqa)",
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(720)],
    )
    days = models.JSONField("Dars kunlari")
    start = models.TimeField("Dars vaqti")
    fee = models.PositiveIntegerField("Oylik narx (so‘m)", validators=[MinValueValidator(1)])
    due_day = models.PositiveSmallIntegerField(
        "Oxirgi to‘lov kuni", default=10, validators=[MinValueValidator(1), MaxValueValidator(31)]
    )
    active = models.BooleanField("Faol", default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def schedule(self):
        return " · ".join(DAYS[int(i)] for i in self.days)


class Guardian(models.Model):
    name = models.CharField("Ota-ona ismi", max_length=100)
    phone = models.CharField("Telefon", max_length=24, unique=True)
    chat = models.BigIntegerField(null=True, unique=True)
    pending_chat = models.BigIntegerField(null=True)
    invite_hash = models.CharField(max_length=64, blank=True)
    expires = models.DateTimeField(null=True)

    def __str__(self):
        return f"{self.name} · {self.phone}"


class Student(models.Model):
    code = models.CharField("O‘quvchi kodi", max_length=32, unique=True)
    name = models.CharField("Ism va familiya", max_length=120)
    guardians = models.ManyToManyField(
        Guardian, related_name="children", blank=True, verbose_name="Ota-onalar"
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} · {self.code}"

    @property
    def initials(self):
        return "".join(p[0] for p in self.name.split()[:2]).upper()


class EnrollmentSet(models.QuerySet):
    def on(self, day):
        return self.filter(start__lte=day).filter(Q(end=None) | Q(end__gte=day))

    def attending(self, day):
        paused = Pause.objects.filter(start__lte=day, end__gte=day).values("enrollment_id")
        return self.on(day).exclude(pk__in=paused)

    def during(self, month, last):
        return self.filter(start__lte=last).filter(Q(end=None) | Q(end__gte=month))


class Enrollment(models.Model):
    student = models.ForeignKey(
        Student, models.PROTECT, related_name="enrollments", verbose_name="O‘quvchi"
    )
    group = models.ForeignKey(
        CourseGroup, models.PROTECT, related_name="enrollments", verbose_name="Guruh"
    )
    start = models.DateField("Boshlanish sanasi", default=timezone.localdate)
    end = models.DateField("Oxirgi dars sanasi", blank=True, null=True)
    objects = EnrollmentSet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "group"], condition=Q(end=None), name="unique_open_enrollment"
            ),
            models.CheckConstraint(
                condition=Q(end=None) | Q(end__gte=models.F("start")), name="enrollment_order"
            ),
        ]

    def __str__(self):
        return f"{self.student} / {self.group}"


class Lesson(models.Model):
    group = models.ForeignKey(CourseGroup, models.PROTECT, verbose_name="Guruh")
    day = models.DateField("Dars sanasi", default=timezone.localdate)
    start = models.TimeField("Dars vaqti")
    state = models.CharField(
        max_length=12,
        default="new",
        choices=[
            ("new", "Kutilmoqda"),
            ("draft", "Qoralama"),
            ("done", "Tasdiqlangan"),
            ("cancel", "Bekor qilingan"),
        ],
    )
    topic = models.CharField("Dars mavzusi", max_length=240, blank=True)
    instructor = models.ForeignKey(User, models.PROTECT, null=True, related_name="taught_lessons")
    version = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["day", "start", "group__name"]
        constraints = [
            models.UniqueConstraint(fields=["group", "day", "start"], name="lesson_slot")
        ]


class Attendance(models.Model):
    lesson = models.ForeignKey(Lesson, models.PROTECT, related_name="marks")
    enrollment = models.ForeignKey(Enrollment, models.PROTECT)
    status = models.CharField(max_length=12, choices=MARKS)
    revision = models.PositiveIntegerField(default=0)
    makeup_day = models.DateField("Qayta dars sanasi", null=True, blank=True)
    makeup_time = models.TimeField("Vaqt", null=True, blank=True)
    made_up = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["lesson", "enrollment"], name="one_mark")]


class Notification(models.Model):
    mark = models.ForeignKey(Attendance, models.PROTECT)
    guardian = models.ForeignKey(Guardian, models.PROTECT, null=True)
    revision = models.PositiveIntegerField()
    chat = models.BigIntegerField(null=True)
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=15,
        choices=[
            ("pending", "Navbatda"),
            ("sent", "Yuborildi"),
            ("unlinked", "Ulanmagan"),
            ("blocked", "Bloklangan"),
            ("unknown", "Tekshiring"),
            ("obsolete", "Bekor qilingan"),
        ],
    )
    attempts = models.PositiveSmallIntegerField(default=0)
    next_try = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["mark", "guardian", "revision"], name="unique_message")
        ]


class Discount(models.Model):
    enrollment = models.ForeignKey(
        Enrollment, models.PROTECT, related_name="discounts", verbose_name="O‘quvchi va guruh"
    )
    kind = models.CharField(
        "Sabab", max_length=12, choices=[("study", "A’lochilik"), ("family", "Oilaviy")]
    )
    percent = models.PositiveSmallIntegerField("Chegirma (%)", validators=[MaxValueValidator(100)])
    note = models.CharField("Asos yoki test natijasi", max_length=180)
    start = models.DateField("Birinchi oy")
    end = models.DateField("Oxirgi oy")
    approved_by = models.ForeignKey(User, models.PROTECT, null=True)


class Bill(models.Model):
    instructor = models.ForeignKey(User, models.PROTECT, null=True, related_name="course_bills")
    enrollment = models.ForeignKey(Enrollment, models.PROTECT, related_name="bills")
    month = models.DateField()
    due = models.DateField()
    price = models.PositiveIntegerField()
    discount = models.PositiveIntegerField(default=0)
    reason = models.CharField(max_length=240, blank=True)
    opening = models.BooleanField(default=False)
    review = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["enrollment", "month"], name="one_bill_per_month"),
            models.CheckConstraint(
                condition=Q(price__gte=models.F("discount")), name="non_negative_bill"
            ),
        ]

    @property
    def amount(self):
        return self.price - self.discount

    @property
    def paid(self):
        return sum(a.amount for a in self.allocations.all() if a.payment.status == "approved")

    @property
    def balance(self):
        return self.amount - self.paid

    @property
    def state(self):
        if self.review:
            return "review"
        if not self.amount:
            return "free"
        if not self.balance:
            return "full"
        return "partial" if self.paid else "unpaid"


class Payment(models.Model):
    reference = models.CharField("Kvitansiya yoki operatsiya raqami", max_length=65, unique=True)
    day = models.DateField("To‘lov sanasi", default=timezone.localdate)
    amount = models.PositiveIntegerField("Jami summa (so‘m)", validators=[MinValueValidator(1)])
    method = models.CharField(
        "To‘lov usuli",
        max_length=10,
        choices=[("cash", "Naqd"), ("card", "Karta"), ("bank", "O‘tkazma")],
    )
    status = models.CharField(
        max_length=10,
        default="pending",
        choices=[
            ("pending", "Tekshiruvda"),
            ("approved", "Tasdiqlangan"),
            ("rejected", "Rad etilgan"),
            ("void", "Bekor qilingan"),
        ],
    )
    creator = models.ForeignKey(User, models.PROTECT, related_name="entered")
    reviewer = models.ForeignKey(User, models.PROTECT, null=True, related_name="reviewed")
    note = models.CharField(max_length=240, blank=True)
    previous = models.ForeignKey("self", models.PROTECT, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)


class Allocation(models.Model):
    payment = models.ForeignKey(Payment, models.PROTECT, related_name="allocations")
    bill = models.ForeignKey(Bill, models.PROTECT, related_name="allocations")
    amount = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["payment", "bill"], name="unique_allocation"),
            models.CheckConstraint(condition=Q(amount__gt=0), name="allocation_positive"),
        ]


class Audit(models.Model):
    actor = models.ForeignKey(User, models.PROTECT, null=True)
    event = models.CharField(max_length=100)
    details = models.TextField()
    created = models.DateTimeField(auto_now_add=True)


class Pause(models.Model):
    enrollment = models.ForeignKey(Enrollment, models.PROTECT, related_name="pauses")
    start = models.DateField("Tanaffus boshlanishi", default=timezone.localdate)
    end = models.DateField("Tanaffusning oxirgi kuni")
    note = models.CharField("Sabab", max_length=160)
    author = models.ForeignKey(User, models.PROTECT)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end__gte=models.F("start")), name="pause_order")
        ]


class Trial(models.Model):
    group = models.ForeignKey(CourseGroup, models.PROTECT, verbose_name="Guruh")
    name = models.CharField("Ism va familiya", max_length=120)
    day = models.DateField("Sinov kuni", default=timezone.localdate)
    note = models.CharField("Izoh", max_length=180, blank=True)
    state = models.CharField(
        "Natija",
        max_length=15,
        choices=[
            ("planned", "Kutilmoqda"),
            ("attended", "Keldi"),
            ("absent", "Kelmadi"),
            ("joined", "Kursga yozildi"),
            ("declined", "Yozilmadi"),
        ],
        default="planned",
    )
    enrollment = models.OneToOneField(Enrollment, models.PROTECT, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["group", "name", "day"], name="trial_slot")]


class Recommendation(models.Model):
    enrollment = models.ForeignKey(Enrollment, models.PROTECT, related_name="proposals")
    teacher = models.ForeignKey(User, models.PROTECT)
    reason = models.CharField("Tavsiya asosi", max_length=240)
    created = models.DateTimeField(auto_now_add=True)
    state = models.CharField(
        max_length=10,
        default="pending",
        choices=[
            ("pending", "Ko‘rib chiqilmoqda"),
            ("approved", "Tasdiqlandi"),
            ("rejected", "Rad etildi"),
        ],
    )
    decision = models.CharField(max_length=240, blank=True)
    discount = models.OneToOneField(Discount, models.PROTECT, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment"], condition=Q(state="pending"), name="pending_proposal"
            )
        ]


class StaffNotice(models.Model):
    recipient = models.ForeignKey(User, models.CASCADE, related_name="inbox")
    group = models.ForeignKey(CourseGroup, models.CASCADE, null=True)
    key = models.CharField(max_length=110, null=True)
    title = models.CharField(max_length=100)
    body = models.CharField(max_length=360)
    link = models.CharField(max_length=200, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-id"]
        constraints = [models.UniqueConstraint(fields=["recipient", "key"], name="staff_event")]


class PayRate(models.Model):
    teacher = models.ForeignKey(
        User, models.PROTECT, related_name="rates", verbose_name="O‘qituvchi"
    )
    month = models.DateField("Amal qilish boshlanadigan oy")
    mode = models.CharField(
        "Hisoblash usuli",
        max_length=12,
        choices=[
            ("lesson", "Har bir tasdiqlangan dars uchun"),
            ("percent", "Tasdiqlangan tushumdan foiz"),
        ],
    )
    rate = models.DecimalField(
        "Stavka (so‘m yoki %)", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["teacher", "month"], name="teacher_month_rate")
        ]
