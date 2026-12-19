from django import template

register = template.Library()


@register.filter
def money(amount):
    if amount is None:
        return "Undisclosed"
    digits = str(amount)
    head = digits[:-3]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(groups + [digits[-3:]])


@register.filter
def tags(value):
    return [skill.strip() for skill in value.split(",") if skill.strip()]


@register.simple_tag
def section(request):
    match = request.resolver_match
    if not match:
        return ""
    key = match.url_name
    return {
        "detail": "listings",
        "apply": "listings",
        "company": "listings",
        "application": "applications",
        "new": "manage",
        "job_edit": "manage",
        "password": "account",
    }.get(key, key)
