from django.core.management.base import BaseCommand
from django.utils import timezone

from center.events import reminders
from center.models import Lesson
from center.services import make_bills, schedule


class Command(BaseCommand):
    help = "Bugungi darslar va oy hisoblarini takrorlamasdan yaratish"

    def handle(self, **options):
        day = timezone.localdate()
        schedule(day)
        for lesson in Lesson.objects.filter(day=day, group__active=True).select_related(
            "group__teacher"
        ):
            reminders(lesson.group.teacher, [lesson])
        self.stdout.write(f"Yangi hisoblar: {make_bills(day.replace(day=1))}")
