from functools import wraps

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from .models import Audit

ROLES = {
    "admin": "Administrator",
    "teacher": "O‘qituvchi",
    "director": "Rahbar",
    "cash": "Kassir",
    "check": "Tekshiruvchi",
}


def roles(user):
    if not hasattr(user, "_bilim_roles"):
        names = set(user.groups.values_list("name", flat=True))
        user._bilim_roles = {r for r, name in ROLES.items() if name in names or user.is_superuser}
    return user._bilim_roles


def allow(*permitted):
    def decorate(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if roles(request.user).isdisjoint(permitted):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorate


def audit(user, event, details):
    Audit.objects.create(actor=user, event=event, details=str(details))


def navigation(request):
    ctx = {"demo": settings.DEMO, "today": timezone.localdate()}
    if not request.user.is_authenticated:
        return ctx
    r = roles(request.user)
    if r & {"admin", "director", "teacher"}:
        from .events import inbox_for

        ctx["unread"] = (
            inbox_for(request.user, bool(r & {"admin", "director"})).filter(read=False).count()
        )
    ctx.update(
        admin="admin" in r,
        director="director" in r,
        cash="cash" in r,
        check="check" in r,
        teacher="teacher" in r,
        academic=bool(r & {"admin", "director", "teacher"}),
        finance=bool(r & {"cash", "director", "check"}),
        overview=bool(r & {"admin", "director"}),
        role_name=next((v for k, v in ROLES.items() if k in r), "Xodim"),
        section=request.resolver_match.url_name if request.resolver_match else "",
    )
    return ctx
