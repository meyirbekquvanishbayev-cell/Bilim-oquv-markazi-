from collections import defaultdict

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .access import allow, audit
from .forms import PaymentForm
from .models import SUBJECTS, Bill, CourseGroup, Payment, Student
from .services import bill_query, decide_payment, enter_payment, make_bills, parse_day
from .sheets import export_bills

STATES = {
    "full": "To‘liq to‘lagan",
    "partial": "Qisman",
    "unpaid": "To‘lamagan",
    "free": "Imtiyozli",
    "late": "Qarzdor",
    "review": "Hisobni tekshirish",
}


@allow("cash", "check", "director")
def bills(request):
    month = parse_day(request.GET.get("month"), True)
    status = request.GET.get("state", "")
    all_months = request.GET.get("all") == "1"
    day = timezone.localdate()
    rows = bill_query()
    if not all_months:
        rows = rows.filter(month=month)
    q = request.GET.get("q", "").strip()
    if q:
        rows = rows.filter(
            Q(enrollment__student__name__icontains=q) | Q(enrollment__student__code__icontains=q)
        )
    group = request.GET.get("group", "")
    if group.isdecimal():
        rows = rows.filter(enrollment__group_id=group)
    if request.GET.get("subject"):
        rows = rows.filter(enrollment__group__subject=request.GET["subject"])
    students = defaultdict(list)
    for bill in rows:
        bill.late = not bill.review and bill.due < day and bill.balance > 0
        students[bill.enrollment.student].append(bill)
    results = []
    for student, items in students.items():
        amount = sum(b.amount for b in items)
        paid = sum(b.paid for b in items)
        late = sum(b.balance for b in items if b.late)
        if any(b.review for b in items):
            state = "review"
        elif not amount:
            state = "free"
        elif amount == paid:
            state = "full"
        else:
            state = "partial" if paid else "unpaid"
        if not status or state == status or (status == "late" and late):
            results.append(
                dict(
                    student=student,
                    items=items,
                    amount=amount,
                    paid=paid,
                    remaining=amount - paid,
                    late=late,
                    state=state,
                    label=STATES[state],
                )
            )
    if request.GET.get("export"):
        audit(request.user, "Excel eksporti", f"{len(results)} o‘quvchi")
        return export_bills(results)
    return render(
        request,
        "bills.html",
        dict(
            rows=results,
            month=month,
            groups=CourseGroup.objects.all(),
            subjects=SUBJECTS,
            states=STATES,
            selected=group,
            all_months=all_months,
            total=sum(r["amount"] for r in results),
            paid=sum(r["paid"] for r in results),
            debt=sum(r["late"] for r in results),
        ),
    )


@require_POST
@allow("director", "cash")
def generate(request):
    month = parse_day(request.POST.get("month"), True)
    n = make_bills(month)
    audit(request.user, "Hisoblar yaratildi", f"{month} · {n} ta")
    messages.success(request, f"{n} ta yangi hisob ochildi. Mavjud hisoblar o‘zgarmadi.")
    return redirect(reverse("bills") + f"?month={month:%Y-%m}")


@require_POST
@allow("director")
@transaction.atomic
def review_bill(request, pk):
    bill = get_object_or_404(Bill.objects.select_for_update(), pk=pk, review=True)
    amount = request.POST.get("amount", "")
    if amount.isdecimal() and 0 <= int(amount) <= bill.amount:
        bill.discount = bill.price - int(amount)
        bill.reason = (bill.reason + " · Davr bo‘yicha tuzatish").strip(" ·")
        bill.review = False
        bill.save()
        audit(request.user, "Hisob tekshirildi", f"#{bill.pk} · {amount}")
    else:
        messages.error(request, "Summa joriy hisobdan oshmasligi kerak.")
    return redirect(reverse("bills") + f"?month={bill.month:%Y-%m}")


@allow("cash", "check", "director")
def payments(request):
    rows = (
        Payment.objects.select_related("creator", "reviewer", "previous")
        .prefetch_related(
            "allocations__bill__enrollment__student", "allocations__bill__enrollment__group"
        )
        .order_by("-pk")
    )
    if request.GET.get("state"):
        rows = rows.filter(status=request.GET["state"])
    if request.GET.get("month"):
        month = parse_day(request.GET["month"], True)
        rows = rows.filter(day__year=month.year, day__month=month.month)
    if request.GET.get("q"):
        q = request.GET["q"].strip()
        rows = rows.filter(
            Q(reference__icontains=q) | Q(allocations__bill__enrollment__student__name__icontains=q)
        ).distinct()
    return render(
        request, "payments.html", dict(rows=rows, states=Payment._meta.get_field("status").choices)
    )


@allow("cash")
def pay(request):
    sid = request.GET.get("student", "")
    student = get_object_or_404(Student, pk=sid) if sid.isdecimal() else None
    rows = (
        [b for b in bill_query().filter(enrollment__student=student, review=False) if b.balance]
        if student
        else []
    )
    previous = None
    if request.GET.get("from", "").isdecimal() and student:
        previous = get_object_or_404(
            Payment.objects.distinct(),
            pk=request.GET["from"],
            status="rejected",
            allocations__bill__enrollment__student=student,
        )
    form = PaymentForm(request.POST or None)
    if request.method == "POST" and student and form.is_valid():
        try:
            parts = {
                b.pk: int(request.POST[f"bill_{b.pk}"])
                for b in rows
                if request.POST.get(f"bill_{b.pk}")
            }
            payment = form.save(commit=False)
            payment.previous = previous
            enter_payment(payment, request.user, parts)
            messages.success(request, "To‘lov tekshiruvga yuborildi.")
            return redirect("payments")
        except (ValueError, IntegrityError) as exc:
            form.add_error(
                None, str(exc) if isinstance(exc, ValueError) else "Kvitansiya raqamini tekshiring."
            )
    return render(
        request,
        "pay.html",
        dict(
            student=student, students=Student.objects.all(), rows=rows, form=form, previous=previous
        ),
    )


@require_POST
@allow("check")
def review_payment(request, pk):
    get_object_or_404(Payment, pk=pk)
    try:
        decide_payment(
            pk, request.user, request.POST.get("action"), request.POST.get("note", "").strip()
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "To‘lov holati yangilandi.")
    return redirect("payments")
