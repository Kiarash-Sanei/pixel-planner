from django.db import transaction

from .problem import Problem, lock

MAX_LENGTH = 100_000


def read(user, date):
    entry = user.diary.filter(date=date).first()
    return entry.text if entry else ""


def write(user, date, text, base):
    """Save the editor's HTML and return what was kept. `base` is the text the edit started from; empty text deletes."""
    if not isinstance(text, str) or len(text) > MAX_LENGTH or "\x00" in text:
        raise Problem("This diary entry is too long.")
    text = text if text.strip() else ""
    with transaction.atomic():
        lock(user)
        if base != read(user, date):
            raise Problem("This diary was changed somewhere else. Copy your text, then reload.", 409)
        if text:
            user.diary.update_or_create(date=date, defaults={"text": text})
        else:
            user.diary.filter(date=date).delete()
    return text
