import nh3
from django.db import transaction

from .problem import Problem, lock

MAX_LENGTH = 100_000

# Exactly what the site's editor can write. Anything else is dropped, and its text kept.
TAGS = {"p", "br", "h2", "h3", "strong", "em", "u", "s", "code", "pre", "ul", "ol", "li", "blockquote", "hr", "a"}
ATTRIBUTES = {"a": {"href", "target"}, "ol": {"start", "type"}, "code": {"class"}, "*": {"dir"}}


def clean(html):
    return nh3.clean(html, tags=TAGS, attributes=ATTRIBUTES, url_schemes={"http", "https", "mailto", "tel"},
                     link_rel="noopener noreferrer nofollow")


def read(user, date):
    entry = user.diary.filter(date=date).first()
    return entry.text if entry else ""


def lock_and_read(user, date):
    """For changing text inside a transaction without missing what someone else writes meanwhile."""
    lock(user)
    return read(user, date)


def write(user, date, text, base):
    """Save the editor's HTML and return what was kept. `base` is the text the edit started from; empty text deletes."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH or "\x00" in text:
        raise Problem("This diary entry is too long.")
    text = clean(text) if text.strip() else ""
    with transaction.atomic():
        lock(user)
        if base != read(user, date):
            raise Problem("This diary was changed somewhere else. Copy your text, then reload.", 409)
        if text:
            user.diary.update_or_create(date=date, defaults={"text": text})
        else:
            user.diary.filter(date=date).delete()
    return text
