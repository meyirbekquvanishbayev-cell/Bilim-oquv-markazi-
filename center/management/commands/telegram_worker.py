import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from django.utils import timezone

from center.models import Notification
from center.telegram import accept_start, deliver


def api(method, **params):
    req = Request(
        f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}",
        data=json.dumps(params).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(req, timeout=10) as res:
            return json.load(res)
    except HTTPError as exc:
        return json.load(exc)


class Command(BaseCommand):
    help = "Telegram botidagi /start so‘rovlari va davomat xabarlari"

    def handle(self, **options):
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_BOT_NAME or settings.DEMO:
            raise CommandError("Demo rejimini o‘chiring va bot kaliti bilan nomini sozlang.")
        offset = 0
        while True:
            close_old_connections()
            try:
                response = api("getUpdates", offset=offset, timeout=3)
                if not response.get("ok"):
                    raise CommandError("Bot so‘rovini tekshiring. Bitta jarayon ishlashi kerak.")
                for update in response["result"]:
                    accept_start(update.get("message", {}))
                    offset = update["update_id"] + 1
                for pk in (
                    Notification.objects.filter(status="pending", next_try__lte=timezone.now())
                    .order_by("pk")
                    .values_list("pk", flat=True)[:50]
                ):
                    deliver(pk, api)
            except (OSError, ValueError):
                time.sleep(10)
