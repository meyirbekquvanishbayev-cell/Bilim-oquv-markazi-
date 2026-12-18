import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .access import allow, audit
from .models import Guardian, Notification


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


@transaction.atomic
def accept_start(message):
    chat = message.get("chat", {})
    command = message.get("text", "").split()
    if chat.get("type") != "private" or len(command) != 2 or command[0] != "/start":
        return
    g = (
        Guardian.objects.select_for_update()
        .filter(invite_hash=digest(command[1]), expires__gt=timezone.now(), chat=None)
        .first()
    )
    if g and not Guardian.objects.filter(chat=chat["id"]).exists():
        g.pending_chat = chat["id"]
        g.invite_hash = ""
        g.save()


@allow("admin")
@transaction.atomic
def notices(request):
    url = None
    configured = bool(settings.TELEGRAM_BOT_NAME and settings.TELEGRAM_BOT_TOKEN)
    if request.method == "POST":
        g = get_object_or_404(Guardian.objects.select_for_update(), pk=request.POST.get("guardian"))
        action = request.POST.get("action")
        if action == "unlink":
            Notification.objects.filter(guardian=g, status="pending").update(status="obsolete")
            g.chat = g.pending_chat = g.expires = None
            g.invite_hash = ""
            audit(request.user, "Telegram uzildi", g.pk)
        elif action == "approve" and g.pending_chat and g.expires > timezone.now():
            if Guardian.objects.filter(chat=g.pending_chat).exists():
                messages.error(request, "Ushbu chat boshqa ota-onaga bog‘langan.")
                return redirect("notices")
            g.chat = g.pending_chat
            g.pending_chat = g.expires = None
            audit(request.user, "Telegram ulandi", g.pk)
        elif action == "invite" and configured and not g.chat:
            code = secrets.token_urlsafe(24)
            g.invite_hash = digest(code)
            g.pending_chat = None
            g.expires = timezone.now() + timedelta(minutes=20)
            url = f"https://t.me/{settings.TELEGRAM_BOT_NAME}?start={code}"
        else:
            messages.error(request, "Ulanish sozlamasi yoki havola muddatini tekshiring.")
            return redirect("notices")
        g.save()
        if not url:
            return redirect("notices")
    qs = Guardian.objects.prefetch_related("children").order_by("name")
    if request.GET.get("q"):
        qs = qs.filter(name__icontains=request.GET["q"])
    notices = Notification.objects.select_related("guardian").order_by("-id")
    if request.GET.get("errors"):
        notices = notices.filter(status__in=["blocked", "unlinked", "unknown"])
    return render(
        request,
        "notices.html",
        dict(guardians=qs, notices=notices[:100], url=url, configured=configured),
    )


@transaction.atomic
def deliver(pk, send):
    n = Notification.objects.select_for_update().get(pk=pk)
    if n.status != "pending":
        return
    g = Guardian.objects.select_for_update().filter(pk=n.guardian_id).first()
    if (
        not g
        or not n.chat
        or n.chat != g.chat
        or n.mark.revision != n.revision
        or not g.children.filter(pk=n.mark.enrollment.student_id).exists()
    ):
        n.status = "obsolete"
    else:
        n.attempts += 1
        try:
            result = send("sendMessage", chat_id=g.chat, text=n.body)
        except OSError:
            result = {}
        if result.get("ok"):
            n.status = "sent"
        elif result.get("error_code") == 403:
            n.status = "blocked"
        elif (
            result.get("error_code") == 429 or result.get("error_code", 0) >= 500
        ) and n.attempts < 4:
            n.next_try = timezone.now() + timedelta(
                seconds=result.get("parameters", {}).get("retry_after", 30 * n.attempts)
            )
        else:
            n.status = "unknown"
    n.save()
