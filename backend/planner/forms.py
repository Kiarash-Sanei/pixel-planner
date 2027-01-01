import datetime

from django import forms

from .models import Book, DatePlan, Event, Profile, Task

MAX_LENGTH = datetime.timedelta(days=31)


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["title", "description", "location", "kind", "part_of_date", "starts_at", "ends_at", "repeat", "repeat_until"]

    def clean(self):
        data = super().clean()
        start, end = data.get("starts_at"), data.get("ends_at")
        if not start or not end:
            return data
        if not 1970 <= start.year <= 2100:
            raise forms.ValidationError("Pick a year between 1970 and 2100.")
        if end <= start:
            raise forms.ValidationError("The event must end after it starts.")
        if end - start > MAX_LENGTH:
            raise forms.ValidationError("Events can last up to 31 days.")
        if not data.get("repeat"):
            data["repeat_until"] = None
        elif data.get("repeat_until") and data["repeat_until"] < start.date():
            raise forms.ValidationError("The repeat must end on or after the event's date.")
        return data


class DatePlanForm(forms.ModelForm):
    class Meta:
        model = DatePlan
        fields = ["person", "description"]
        error_messages = {"person": {"required": "Who is the date with?"}}


class TaskForm(forms.ModelForm):
    """`waits_for` is checked in services/tasks.py, which knows the user's other tasks."""

    class Meta:
        model = Task
        fields = ["name", "due"]
        error_messages = {"name": {"required": "Name the task."}}

    def clean_due(self):
        due = self.cleaned_data["due"]
        if due and not 1970 <= due.year <= 2100:
            raise forms.ValidationError("Pick a year between 1970 and 2100.")
        return due


class BookForm(forms.ModelForm):
    pages = forms.IntegerField(min_value=1, max_value=100_000, error_messages={
        "required": "How many pages does the book have?", "invalid": "Pages must be a whole number.",
        "min_value": "A book has at least 1 page.", "max_value": "A book can have up to 100000 pages."})

    class Meta:
        model = Book
        fields = ["name", "pages"]
        error_messages = {"name": {"required": "Name the book."}}


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["name", "nickname"]


def clean_day(raw):
    """Validate one mood entry. Returns model fields, or raises ValueError."""
    if not isinstance(raw, dict):
        raise ValueError("Each entry must be an object.")
    mood, tags, note = raw.get("mood"), raw.get("tags", []), raw.get("note", "")
    if type(mood) is not int or not 1 <= mood <= 5:
        raise ValueError("Mood must be a number from 1 to 5.")
    if not isinstance(tags, list) or len(tags) > 5 or not all(isinstance(t, str) and 0 < len(t) <= 20 for t in tags):
        raise ValueError("Use up to 5 tags of 1 to 20 characters.")
    if not isinstance(note, str) or len(note) > 140:
        raise ValueError("Notes can have up to 140 characters.")
    if any("\x00" in text for text in [*tags, note]):
        raise ValueError("Text contains an invalid character.")
    return {"mood": mood, "tags": tags, "note": note}
