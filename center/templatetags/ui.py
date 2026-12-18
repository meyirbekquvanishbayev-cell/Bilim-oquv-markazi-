from django import template

register = template.Library()
MONTHS = "yanvar fevral mart aprel may iyun iyul avgust sentabr oktabr noyabr dekabr".split()


@register.filter
def money(value):
    return f"{int(value or 0):,}".replace(",", " ")


@register.filter
def uzdate(value):
    return f"{value.day}-{MONTHS[value.month - 1]}, {value.year}"


@register.filter
def period(value):
    return f"{MONTHS[value.month - 1].capitalize()} {value.year}"


@register.filter
def fullname(user):
    return user.get_full_name() or user.username


@register.filter
def initials(user):
    return "".join(p[0].upper() for p in fullname(user).split()[:2])


@register.simple_tag
def icon(name):
    from django.templatetags.static import static
    from django.utils.html import format_html

    return format_html(
        '<svg class="icon" aria-hidden="true"><use href="{}#{}"></use></svg>',
        static("icons.svg"),
        name,
    )
