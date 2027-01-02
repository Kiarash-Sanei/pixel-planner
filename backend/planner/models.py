import datetime

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import F, Q


class Profile(models.Model):
    """How the user wants to be shown. The row is created on the first change."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, primary_key=True, related_name="profile")
    name = models.CharField(max_length=100, blank=True)
    nickname = models.CharField(max_length=50, blank=True)
    avatar = models.BinaryField(blank=True, default=b"")  # A small JPEG, resized by the browser.
    # Where the user is, as last reported by their browser. Decides which day is today.
    time_zone = models.CharField(max_length=64, blank=True)
    # Shown first on the site. Dates are stored in the Gregorian calendar either way.
    main_calendar = models.CharField(max_length=10, default="gregorian")
    # Secret part of the address Google Calendar reads the events from. Empty means the link is off.
    calendar_token = models.CharField(max_length=64, null=True, unique=True)
    calendar_zone = models.CharField(max_length=64, default="UTC")
    # First and last day the link covers. Both empty means every event.
    calendar_from = models.DateField(null=True)
    calendar_to = models.DateField(null=True)
    # The character on the site, and the kinds of messages it keeps to itself. See services/assistant.py.
    assistant_on = models.BooleanField(default=True)
    assistant_quiet = ArrayField(models.CharField(max_length=20), default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Day(models.Model):
    """One mood entry per user and date."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="days")
    date = models.DateField()
    mood = models.PositiveSmallIntegerField()
    tags = ArrayField(models.CharField(max_length=20), size=5, default=list, blank=True)
    note = models.CharField(max_length=140, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "date"], name="day_unique_per_user"),
            models.CheckConstraint(condition=Q(mood__gte=1, mood__lte=5), name="day_mood_range"),
        ]


class ClearedDay(models.Model):
    """A mood removed by "Clear all moods", kept for a while so clearing can be undone."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="cleared_days")
    restore_code = models.CharField(max_length=32, db_index=True)  # Shared by everything cleared at once.
    date = models.DateField()
    mood = models.PositiveSmallIntegerField()
    tags = ArrayField(models.CharField(max_length=20), size=5, default=list, blank=True)
    note = models.CharField(max_length=140, blank=True)
    cleared_at = models.DateTimeField(auto_now_add=True)


class DiaryEntry(models.Model):
    """What the user wrote about a day. Separate from Day, which needs a mood."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="diary")
    date = models.DateField()
    text = models.TextField()  # HTML from the editor. Only show it through the editor, which drops unknown tags.
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "date"], name="diary_unique_per_user")]


class DatePlan(models.Model):
    """A day spent on a date with someone. Its events are the day's events with `part_of_date`."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="date_plans")
    date = models.DateField()
    person = models.CharField(max_length=100)
    description = models.TextField(max_length=4000, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "date"], name="date_plan_unique_per_user")]


class Event(models.Model):
    """A calendar event. A repeating event is one row, expanded when read."""

    class Repeat(models.TextChoices):
        NONE = ""
        DAILY = "daily"
        WEEKLY = "weekly"
        MONTHLY = "monthly"
        YEARLY = "yearly"

    class Kind(models.TextChoices):
        SERIOUS = "serious"
        FUN = "fun"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="events")
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(max_length=4000, blank=True)
    location = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=10, choices=Kind, default=Kind.SERIOUS)
    part_of_date = models.BooleanField(default=False)
    starts_at = models.DateTimeField()
    # Exclusive.
    ends_at = models.DateTimeField()
    repeat = models.CharField(max_length=10, choices=Repeat, default=Repeat.NONE, blank=True)
    # 2 means every other day, week, month or year.
    every = models.PositiveSmallIntegerField(default=1)
    # For weekly repeats: 0 is Monday. Empty means the weekday it starts on. Always includes that one otherwise.
    weekdays = ArrayField(models.PositiveSmallIntegerField(), default=list, blank=True)
    # The task this time was planned for.
    task = models.ForeignKey("Task", models.SET_NULL, related_name="events", null=True, blank=True)
    # Last date an occurrence may start on; empty means forever.
    repeat_until = models.DateField(null=True, blank=True)
    # Occurrences deleted or edited on their own.
    skipped_dates = ArrayField(models.DateField(), default=list, blank=True)
    # Start dates of occurrences marked as done. A single event holds its own date.
    done_dates = ArrayField(models.DateField(), default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["user", "starts_at"], name="event_user_start")]
        constraints = [
            models.CheckConstraint(condition=Q(ends_at__gt=F("starts_at")), name="event_ends_after_start"),
        ]

    def occurs_on(self, date: datetime.date) -> bool:
        """Whether an occurrence starts on this date."""
        first = self.starts_at.date()
        if date == first:
            return date not in self.skipped_dates
        if not self.repeat or date < first or date in self.skipped_dates:
            return False
        if self.repeat_until and date > self.repeat_until:
            return False
        if self.repeat == self.Repeat.DAILY:
            return (date - first).days % self.every == 0
        if self.repeat == self.Repeat.WEEKLY:
            # Weeks start on Monday, as in the calendar file.
            weeks = (date.toordinal() - date.weekday() - first.toordinal() + first.weekday()) // 7
            return weeks % self.every == 0 and date.weekday() in (self.weekdays or [first.weekday()])
        # Like Google Calendar, months without the day (31st, Feb 29) are skipped.
        if self.repeat == self.Repeat.MONTHLY:
            return date.day == first.day and ((date.year - first.year) * 12 + date.month - first.month) % self.every == 0
        return (date.month, date.day) == (first.month, first.day) and (date.year - first.year) % self.every == 0

    def occurrences(self, start: datetime.datetime, end: datetime.datetime):
        """Start times of occurrences that overlap [start, end)."""
        length = self.ends_at - self.starts_at
        if not self.repeat:
            if self.starts_at < end and self.ends_at > start and self.occurs_on(self.starts_at.date()):
                yield self.starts_at
            return
        date = max((start - length).date(), self.starts_at.date())
        while date <= end.date():
            begins = datetime.datetime.combine(date, self.starts_at.time())
            if begins < end and begins + length > start and self.occurs_on(date):
                yield begins
            date += datetime.timedelta(days=1)


class Task(models.Model):
    """Something to do that isn't tied to a day."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="tasks")
    name = models.CharField(max_length=200)
    due = models.DateField(null=True, blank=True)
    # Tasks that must be done before this one. Never a circle; see services/tasks.py.
    waits_for = models.ManyToManyField("self", symmetrical=False, related_name="needed_by", blank=True)
    done_at = models.DateTimeField(null=True)  # Empty means not done.
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class SleepCorrection(models.Model):
    """How long the user slept before a day, when the time worked out from the events is wrong."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="sleep_corrections")
    date = models.DateField()  # The day they woke up.
    minutes = models.PositiveSmallIntegerField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "date"], name="sleep_unique_per_user"),
            models.CheckConstraint(condition=Q(minutes__lte=24 * 60), name="sleep_within_a_day"),
        ]


class Book(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="books")
    name = models.CharField(max_length=200)
    pages = models.PositiveIntegerField()
    target = models.DateField(null=True, blank=True)  # The day the user wants to finish it by.
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class ReadingDay(models.Model):
    """The page a book was on at the end of a day. Pages read are the difference to the day before it."""

    book = models.ForeignKey(Book, models.CASCADE, related_name="days")
    date = models.DateField()
    page = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["book", "date"], name="reading_unique_per_book")]


class Habit(models.Model):
    """Something to do every day."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="habits")
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class HabitDay(models.Model):
    """A day a habit was done."""

    habit = models.ForeignKey(Habit, models.CASCADE, related_name="days")
    date = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["habit", "date"], name="habit_day_unique")]


class Reflection(models.Model):
    """What the user wrote about a week. As private as the diary."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="reflections")
    week = models.DateField()  # Its Monday.
    text = models.TextField(max_length=4000)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "week"], name="reflection_unique_per_user")]


class DismissedMessage(models.Model):
    """Something the assistant said that the user doesn't want to see again."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="dismissed_messages")
    key = models.CharField(max_length=100)
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "key"], name="dismissed_unique_per_user")]


class AgentConnection(models.Model):
    """An AI agent the user approved. Without this row its tokens are refused."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="agent_connections")
    application = models.ForeignKey(settings.OAUTH2_PROVIDER_APPLICATION_MODEL, models.CASCADE, related_name="+")
    permissions = ArrayField(models.CharField(max_length=20))
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "application"], name="agent_unique_per_user")]


class AgentAction(models.Model):
    """Something an agent changed. Says what and when, never the text."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="agent_actions")
    agent = models.CharField(max_length=255)  # Its name, which outlives the connection.
    tool = models.CharField(max_length=50)
    target = models.CharField(max_length=100, blank=True)  # A date or an ID.
    at = models.DateTimeField(auto_now_add=True)


class Throttle(models.Model):
    """How often something happened since `starts_at`. See services/limits.py."""

    key = models.CharField(max_length=300, primary_key=True)
    starts_at = models.DateTimeField()
    count = models.PositiveIntegerField()
