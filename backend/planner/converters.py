import datetime

from django.urls import register_converter


class DateConverter:
    regex = r"\d{4}-\d{2}-\d{2}"

    def to_python(self, value):
        return datetime.date.fromisoformat(value)  # ValueError means no match, so 404.

    def to_url(self, value):
        return value.isoformat()


register_converter(DateConverter, "date")
