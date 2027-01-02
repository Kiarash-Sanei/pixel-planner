from ...services import books
from ...services.problem import Problem, version_of
from ..registry import date, number, text, tool
from ..shapes import VERSION

BOOK = number("The book's `id`.")
DATE = date("The day of reading.")
FIELDS = {
    "name": text("The book's name.", maxLength=200),
    "pages": number("How many pages it has.", minimum=1, maximum=100_000),
    "target": {**date("The day to finish it by. null removes it."), "type": ["string", "null"]},
}


def book_facts(book):
    return {**books.book_json(book), "version": version_of(book)}


def shown(agent, book_id):
    return book_facts(books.find(agent.user, book_id))


def day_of(facts, date):
    return next((day for day in facts["days"] if day["date"] == date.isoformat()), None)


@tool("List books", "read")
def list_books(agent):
    """Every book with its number of pages, the page reached and whether it is finished, newest first. `pace` says when the
    last two weeks of reading would finish it, and `needed_per_day` what its target takes. get_book has the progress of each day."""
    return {"books": [{key: value for key, value in book_facts(book).items() if key != "days"} for book in books.all_books(agent.user)]}


@tool("Get a book", "read", ["book_id"], book_id=BOOK)
def get_book(agent, book_id):
    """One book with its progress: for each day, the page reached and how many pages were read."""
    return shown(agent, book_id)


@tool("Add a book", "write", ["name", "pages"], **FIELDS)
def create_book(agent, **fields):
    """Add a book to read. Log progress in it with log_reading."""
    return shown(agent, books.create(agent.user, fields)["id"])


@tool("Change a book", "write", ["book_id", "version"], book_id=BOOK, version=VERSION, **FIELDS)
def update_book(agent, book_id, version, **fields):
    """Rename a book, or change its number of pages or the day to finish it by. Anything left out keeps its value. Returns the book before and after."""
    if not fields:
        raise Problem("Say what to change.")
    before = shown(agent, book_id)
    books.edit(agent.user, book_id, fields, version)
    return {"before": before, "after": shown(agent, book_id)}


@tool("Delete a book", "delete", ["book_id"], book_id=BOOK)
def delete_book(agent, book_id):
    """Delete a book with the progress of every day. Returns what was removed; create_book and log_reading can bring it back."""
    removed = shown(agent, book_id)
    books.remove(agent.user, book_id)
    return {"removed": removed}


@tool("Log reading", "write", ["book_id", "date", "page"], book_id=BOOK, date=DATE,
      page=number("The page reached by the end of that day, not how many were read.", minimum=1))
def log_reading(agent, book_id, date, page):
    """Save how far the user got in a book on a day, replacing what that day had. Returns that day before and after, and the book."""
    before = day_of(shown(agent, book_id), date)
    books.log(agent.user, book_id, date, page)
    after = shown(agent, book_id)
    return {"before": before, "after": day_of(after, date), "book": after}


@tool("Remove a day of reading", "delete", ["book_id", "date"], book_id=BOOK, date=DATE)
def delete_reading(agent, book_id, date):
    """Remove the progress of one day. Returns what was removed; log_reading can bring it back."""
    removed = day_of(shown(agent, book_id), date)
    if not removed:
        raise Problem(f"Nothing was read in this book on {date}.", 404)
    books.remove_day(agent.user, book_id, date)
    return {"removed": removed, "book": shown(agent, book_id)}
