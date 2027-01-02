import datetime

from django import forms
from django.contrib.postgres.forms import SimpleArrayField

from .models import Book, DatePlan, Event, Habit, Profile, Task

MAX_LENGTH = datetime.timedelta(days=31)


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class EventForm(forms.ModelForm):
    """Leaving out `every` or `weekdays` keeps what the event has."""

    every = forms.IntegerField(required=False, min_value=1, max_value=99, error_messages={
        "invalid": "Repeat every 1 to 99.", "min_value": "Repeat every 1 to 99.", "max_value": "Repeat every 1 to 99."})
    weekdays = SimpleArrayField(forms.IntegerField(min_value=0, max_value=6), required=False,
                                error_messages={"item_invalid": "Weekdays are numbers from 0, Monday, to 6, Sunday."})

    class Meta:
        model = Event
        fields = ["title", "description", "location", "kind", "part_of_date", "starts_at", "ends_at", "repeat", "every", "weekdays",
                  "repeat_until", "task"]
        error_messages = {"task": {"invalid_choice": "That task no longer exists. Reload the page."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["task"].queryset = self.instance.user.tasks.all()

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
        if "every" not in self.data:
            data["every"] = self.instance.every
        if "weekdays" not in self.data:
            data["weekdays"] = self.instance.weekdays
        data["every"] = (data.get("every") or 1) if data.get("repeat") else 1
        data["weekdays"] = sorted(set(data.get("weekdays") or [])) if data.get("repeat") == Event.Repeat.WEEKLY else []
        if data["weekdays"] and start.weekday() not in data["weekdays"]:
            day = WEEKDAYS[start.weekday()]
            raise forms.ValidationError(f"The event starts on a {day}, so {day} must be one of its weekdays.")
        if data["weekdays"] == [start.weekday()]:
            data["weekdays"] = []
        # A ModelForm skips fields that were left out, so a default would win over the values above.
        self.instance.every, self.instance.weekdays = data["every"], data["weekdays"]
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
        fields = ["name", "pages", "target"]
        error_messages = {"name": {"required": "Name the book."}}

    def clean_target(self):
        target = self.cleaned_data["target"]
        if target and not 1970 <= target.year <= 2100:
            raise forms.ValidationError("Pick a year between 1970 and 2100.")
        return target


class HabitForm(forms.ModelForm):
    class Meta:
        model = Habit
        fields = ["name"]
        error_messages = {"name": {"required": "Name the habit."}}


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
