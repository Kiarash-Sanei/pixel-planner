"""Books and how far the user got in them each day."""

from django.db import transaction
from django.shortcuts import get_object_or_404

from ..forms import BookForm
from ..models import Book, ReadingDay
from .clock import latest_today
from .problem import Problem, check, check_version, lock


def book_json(book):
    """`days` holds the page reached and the pages read on each day, oldest first."""
    days, page = [], 0
    for row in sorted(book.days.all(), key=lambda row: row.date):
        days.append({"date": row.date.isoformat(), "page": row.page, "read": row.page - page})
        page = row.page
    return {"id": book.pk, "name": book.name, "pages": book.pages, "page": page, "finished": page == book.pages, "days": days}


def all_books(user):
    """Newest first."""
    return list(user.books.prefetch_related("days").order_by("-pk"))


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
    return _save(book, {"name": book.name, "pages": book.pages, **changes})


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
