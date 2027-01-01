from django.http import JsonResponse

from ..services import books
from .http import api, no_content


@api("GET", "POST")
def collection(request):
    """GET every book with its days. POST adds one."""
    if request.method == "POST":
        return JsonResponse(books.create(request.user, request.json), status=201)
    return JsonResponse({"books": [books.book_json(book) for book in books.all_books(request.user)]})


@api("PUT", "DELETE")
def book(request, book_id):
    if request.method == "DELETE":
        books.remove(request.user, book_id)
        return no_content()
    return JsonResponse(books.change(request.user, book_id, request.json))


@api("PUT", "DELETE")
def day(request, book_id, date):
    """Save or remove the page reached on a day. Both return the book."""
    if request.method == "DELETE":
        return JsonResponse(books.remove_day(request.user, book_id, date))
    return JsonResponse(books.log(request.user, book_id, date, request.json.get("page")))
