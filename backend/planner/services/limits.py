"""Counters in the database, because each server process has its own memory."""

import datetime

from django.conf import settings
from django.db import connection

from .problem import Problem


def count(key, seconds, add=1):
    """How often `key` was counted in the current window, including this time."""
    with connection.cursor() as cursor:
        cursor.execute(
            """INSERT INTO planner_throttle AS t (key, starts_at, count) VALUES (%s, %s, %s)
               ON CONFLICT (key) DO UPDATE SET
                 count = CASE WHEN t.starts_at < %s THEN 0 ELSE t.count END + %s,
                 starts_at = CASE WHEN t.starts_at < %s THEN EXCLUDED.starts_at ELSE t.starts_at END
               RETURNING count""",
            [key, now := datetime.datetime.now(), add, old := now - datetime.timedelta(seconds=seconds), add, old])
        return cursor.fetchone()[0]


def allow(key, limit, seconds, message="Too many requests. Wait a minute, then try again."):
    if count(key, seconds) > limit:
        raise Problem(message, 429)


def address_of(request):
    """Where a request comes from. On Vercel the header is set by Vercel, so it can't be forged."""
    forwarded = request.headers.get("X-Real-IP") if settings.ON_VERCEL else None
    return forwarded or request.META.get("REMOTE_ADDR", "")


class Attempts:
    """Stops password guessing: a few wrong tries, then a pause."""

    LIMIT, SECONDS = 10, 15 * 60

    def __init__(self, key):
        self.key = f"password:{key}"

    def check(self):
        if count(self.key, self.SECONDS, add=0) >= self.LIMIT:
            raise Problem("Too many wrong passwords. Wait 15 minutes, then try again.", 429)

    def failed(self):
        count(self.key, self.SECONDS)
