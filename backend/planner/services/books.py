"""Books and how far the user got in them each day."""

import datetime
import math

from django.db import transaction
from django.shortcuts import get_object_or_404

from ..forms import BookForm
from ..models import Book, ReadingDay
from .clock import latest_today, today as today_of
from .problem import Problem, check, check_version, lock


PACE_DAYS = datetime.timedelta(days=14)


def pace_of(book, rows, today):
    """Pages per day over the last two weeks and when that finishes the book, or None without enough days to tell."""
    page = rows[-1].page if rows else 0
    if page == book.pages:
        return None
    start = today - PACE_DAYS
    recent = [row for row in rows if start < row.date <= today]
    if len(recent) < 2:
        return None
    # Count from the last day before the two weeks. Without one, the first day's pages may have been read long ago.
    before = next((row for row in reversed(rows) if row.date <= start), None)
    since, first_page = (start, before.page) if before else (recent[0].date, recent[0].page)
    per_day = (recent[-1].page - first_page) / max(1, (today - since).days)
    if per_day <= 0:
        return None
    days = math.ceil((book.pages - page) / per_day)
    finish = today + datetime.timedelta(days=days) if days < 3660 else None
    return finish and {"per_day": round(per_day, 1), "finish": finish.isoformat()}


def needed_of(book, page, today):
    """Pages a day, counting today, to finish by the target. None without a target that is still ahead."""
    if not book.target or page == book.pages or book.target < today:
        return None
    return math.ceil((book.pages - page) / ((book.target - today).days + 1))


def book_json(book, today=None):
    """`days` holds the page reached and the pages read on each day, oldest first."""
    today = today or today_of(book.user)
    rows = sorted(book.days.all(), key=lambda row: row.date)
    days, page = [], 0
    for row in rows:
        days.append({"date": row.date.isoformat(), "page": row.page, "read": row.page - page})
        page = row.page
    return {"id": book.pk, "name": book.name, "pages": book.pages, "page": page, "finished": page == book.pages,
            "target": book.target.isoformat() if book.target else None, "needed_per_day": needed_of(book, page, today),
            "pace": pace_of(book, rows, today), "days": days}


def all_books(user):
    """Newest first."""
    return list(user.books.prefetch_related("days").order_by("-pk"))


def all_json(user):
    today = today_of(user)
    return [book_json(book, today) for book in all_books(user)]


def find(user, book_id):
    return get_object_or_404(user.books, pk=book_id)


def _save(book, fields):
    book = check(BookForm(fields, instance=book))
    furthest = book.days.order_by("-page").first() if book.pk else None
    if furthest and furthest.page > book.pages:
        raise Problem(f"You already reached page {furthest.page}, so the book can't have fewer pages.")
    book.save()
    return book_json(book)


def create(user, fields):
    return _save(Book(user=user), fields)


@transaction.atomic
def change(user, book_id, fields):
    """Replace a book's fields."""
    lock(user)
    return _save(find(user, book_id), fields)


@transaction.atomic
def edit(user, book_id, changes, version=None):
    """Like `change`, but fields left out keep their value."""
    lock(user)
    book = find(user, book_id)
    check_version(book, version)
    return _save(book, {"name": book.name, "pages": book.pages, "target": book.target, **changes})


def remove(user, book_id):
    find(user, book_id).delete()


@transaction.atomic
def log(user, book_id, date, page):
    """Save the page reached by the end of a day, replacing what that day had."""
    lock(user)
    book = find(user, book_id)
    if type(page) is not int or not 1 <= page <= book.pages:
        raise Problem(f"The page must be between 1 and {book.pages}.")
    if date > latest_today():
        raise Problem("You can't log reading for a day that hasn't come yet.")
    before = book.days.filter(date__lt=date).order_by("-date").first()
    after = book.days.filter(date__gt=date).order_by("date").first()
    if before and page < before.page:
        raise Problem(f"You were already on page {before.page} on {before.date}. Enter that page or a later one.")
    if after and page > after.page:
        raise Problem(f"You were only on page {after.page} on {after.date}. Enter that page or an earlier one.")
    ReadingDay.objects.update_or_create(book=book, date=date, defaults={"page": page})
    return book_json(book)


@transaction.atomic
def remove_day(user, book_id, date):
    lock(user)
    book = find(user, book_id)
    book.days.filter(date=date).delete()
    return book_json(book)
