from datetime import date, datetime
from io import BytesIO
from zipfile import ZipFile

from django.contrib import messages
from django.core import signing
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from .access import allow, audit
from .models import Bill, CourseGroup, Discount, Enrollment, Guardian, Student

HEADER = [
    "Kod",
    "Ism va familiya",
    "Ota-ona",
    "Telefon",
    "Guruh",
    "Boshlanish",
    "Tarif",
    "Imtiyoz",
    "Foiz",
    "Qarz",
    "Qarz oyi",
    "Muddat",
]


def workbook(name, header, rows):
    book = Workbook()
    sheet = book.active
    sheet.append(header)
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="284CC9")
        cell.font = Font(bold=True, color="FFFFFF")
        sheet.column_dimensions[cell.column_letter].width = 23
    for row in rows:
        sheet.append(row)
        for cell in sheet[sheet.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    res = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    res["Content-Disposition"] = f'attachment; filename="{name}.xlsx"'
    book.save(res)
    return res


def export_bills(results):
    return workbook(
        "bilim-hisoblar",
        [
            "Kod",
            "Ism",
            "Guruh",
            "Oy",
            "Muddat",
            "Haq",
            "To‘landi",
            "Qoldiq",
            "Qarz",
            "Umumiy holat",
        ],
        (
            [
                r["student"].code,
                r["student"].name,
                b.enrollment.group.name,
                b.month,
                b.due,
                b.amount,
                b.paid,
                b.balance,
                b.balance if b.late else 0,
                r["label"],
            ]
            for r in results
            for b in r["items"]
        ),
    )


def read_file(upload):
    if upload.size > 2_000_000:
        raise ValueError
    raw = upload.read()
    with ZipFile(BytesIO(raw)) as archive:
        if sum(i.file_size for i in archive.infolist()) > 12_000_000:
            raise ValueError
    sheet = load_workbook(BytesIO(raw), read_only=True).active
    rows = sheet.iter_rows(values_only=True, max_col=12, max_row=502)
    if list(next(rows)) != HEADER:
        raise ValueError
    data = [
        [
            str(v.date() if isinstance(v, datetime) else v if v is not None else "").strip()
            for v in row
        ]
        for row in rows
        if any(row)
    ]
    if not 0 < len(data) <= 500:
        raise ValueError
    return data


@transaction.atomic
def apply_rows(rows, save):
    errors = []
    seen = set()
    total = 0
    for i, row in enumerate(rows, 2):
        code, name, parent, phone, group, start, price, reason, pct, debt, month, due = row
        try:
            with transaction.atomic():
                if (
                    not all([code, name, group, start, price])
                    or any(len(v) > 100 for v in row)
                    or len(code) > 32
                    or len(phone) > 24
                ):
                    raise ValueError("Majburiy ustunlar yoki matn uzunligini tekshiring.")
                g = CourseGroup.objects.filter(name=group).first()
                if not g or str(g.fee) != price:
                    raise ValueError("Guruh yoki tarif mos emas.")
                if (code, group) in seen:
                    raise ValueError("Takroriy qator.")
                seen.add((code, group))
                s, _ = Student.objects.get_or_create(code=code, defaults={"name": name})
                if s.name != name:
                    raise ValueError("Bu kod boshqa ism bilan yozilgan.")
                if phone or parent:
                    if not (parent and phone):
                        raise ValueError("Ota-ona ismi va telefoni birga kiritiladi.")
                    p, _ = Guardian.objects.get_or_create(phone=phone, defaults={"name": parent})
                    if p.name != parent or (p.chat and not s.guardians.filter(pk=p.pk).exists()):
                        raise ValueError("Ota-ona aloqasini qo‘lda tekshiring.")
                    s.guardians.add(p)
                e, _ = Enrollment.objects.get_or_create(
                    group=g, student=s, start=date.fromisoformat(start)
                )
                if int(pct or 0):
                    if not 0 < int(pct) <= 100 or reason not in ["study", "family"]:
                        raise ValueError("Chegirma asosi yoki foizi noto‘g‘ri.")
                    current = timezone.localdate().replace(day=1)
                    Discount.objects.get_or_create(
                        enrollment=e,
                        kind=reason,
                        start=current,
                        end=current,
                        percent=int(pct),
                        note="Excel",
                    )
                amount = int(debt or 0)
                if amount < 0 or amount > 2_000_000_000:
                    raise ValueError("Qarz summasi noto‘g‘ri.")
                if amount:
                    bill, _ = Bill.objects.get_or_create(
                        enrollment=e,
                        month=date.fromisoformat(month[:7] + "-01"),
                        defaults={
                            "instructor": g.teacher,
                            "price": amount,
                            "opening": True,
                            "due": date.fromisoformat(due),
                        },
                    )
                    if not bill.opening or bill.price != amount or str(bill.due) != due:
                        raise ValueError("Shu oy uchun boshqa hisob bor.")
                    total += amount
        except (ValueError, IntegrityError) as exc:
            detail = (
                str(exc)
                if isinstance(exc, ValueError) and str(exc).endswith(".")
                else "Sana, raqam yoki a’zolikni tekshiring."
            )
            errors.append(f"{i}-qator. {detail}")
    if errors or not save:
        transaction.set_rollback(True)
    return errors, total


@allow("admin")
def upload(request):
    if request.GET.get("sample"):
        return workbook("bilim-shablon", HEADER, [])
    context = {}
    if request.method == "POST":
        token = request.POST.get("confirm")
        try:
            if token:
                data = signing.loads(token, salt=f"import-{request.user.pk}", max_age=600)
            else:
                data = read_file(request.FILES["file"])
        except Exception:
            messages.error(
                request,
                "Excel fayli yaroqsiz yoki tasdiqlash muddati tugagan. Shablondan foydalaning.",
            )
        else:
            errors, total = apply_rows(data, bool(token))
            if not errors and token:
                audit(request.user, "Excel importi", f"{len(data)} satr, {total} so‘m")
                messages.success(request, "Ro‘yxat yuklandi.")
                return redirect("students")
            context = dict(
                errors=errors,
                total=total,
                data=data,
                headers=HEADER,
                token=signing.dumps(data, salt=f"import-{request.user.pk}", compress=True)
                if not errors
                else "",
            )
    return render(request, "import.html", context)
