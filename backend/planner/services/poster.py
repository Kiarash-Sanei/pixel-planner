"""The year as a picture, like the site's Year PNG. Colors, hours and totals only: notes, tags and titles must never be drawn."""

import datetime
import io

from PIL import Image, ImageDraw, ImageFont

from . import events, jalali, sleep, stats
from .problem import Problem

SIZE = (1080, 1888)
SCALE = 2  # Drawn larger, then shrunk, for smooth corners.
BG, SURFACE, LINE, INK, MUTED, EMPTY, FUTURE = "#070b14", "#14233d", "#263b5e", "#eaf3fc", "#a3b5cd", "#0c1628", "#101c33"
MOODS = [("Rough", "#33476a", "#ffffff"), ("Low", "#3f74a8", "#ffffff"), ("Calm", "#59a6dc", "#06182a"),
         ("Good", "#98d5fb", "#06182a"), ("Great", "#e6f6ff", "#06182a")]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CARD, LEFT, GRID_X, GRID_Y = 56, 112, 150, 236
CELL_W, CELL_H, GAP_X, GAP_Y = 58, 40, 11, 5


class Canvas:
    def __init__(self):
        self.image = Image.new("RGB", [side * SCALE for side in SIZE], BG)
        self.draw = ImageDraw.Draw(self.image)
        self.fonts = {}

    def box(self, x, y, width, height, radius, color, outline=None):
        self.draw.rounded_rectangle([x * SCALE, y * SCALE, (x + width) * SCALE - 1, (y + height) * SCALE - 1], radius * SCALE, color,
                                    outline, 3 * SCALE if outline else 0)

    def text(self, value, x, y, size, color, anchor="ls", bold=False):
        """`y` is the baseline. Returns the width."""
        font = self.fonts.setdefault(size, ImageFont.load_default(size * SCALE))
        self.draw.text((x * SCALE, y * SCALE), value, color, font, anchor, stroke_width=SCALE / 3 if bold else 0)
        return font.getlength(value) / SCALE

    def png(self):
        out = io.BytesIO()
        self.image.resize(SIZE, Image.Resampling.LANCZOS).save(out, "PNG", optimize=True)
        return out.getvalue()


def year_png(user, year, today, calendar="gregorian"):
    solar = calendar == "jalali"
    if not (1349 <= year <= 1478 if solar else 1970 <= year <= 2100):
        raise Problem("That year is out of range.")
    start = jalali.to_gregorian if solar else datetime.date
    first, last = start(year, 1, 1), start(year + 1, 1, 1)
    moods = dict(user.days.filter(date__gte=first, date__lt=last).values_list("date", "mood"))
    hours = events.hours(user, first, last)
    nights = sleep.between(user, first, last)
    canvas = Canvas()
    canvas.box(CARD, CARD, SIZE[0] - 2 * CARD, SIZE[1] - 2 * CARD, 28, SURFACE, LINE)
    canvas.text(f"Pixel · {year}", LEFT, CARD + 86, 44, INK, bold=True)
    canvas.text("A year of moods", LEFT, CARD + 124, 22, MUTED)
    for index, month in enumerate(jalali.MONTHS if solar else MONTHS):
        canvas.text(month[:3], GRID_X + index * (CELL_W + GAP_X) + CELL_W / 2, GRID_Y - 16, 18, MUTED, "ms", bold=True)
    for day in range(1, 32):
        if day in (1, 31) or day % 5 == 0:
            canvas.text(str(day), GRID_X - 14, GRID_Y + (day - 1) * (CELL_H + GAP_Y) + 26, 16, MUTED, "rs")

    date = first
    while date < last:
        _, month, day = jalali.from_gregorian(date) if solar else (date.year, date.month, date.day)
        x, y = GRID_X + (month - 1) * (CELL_W + GAP_X), GRID_Y + (day - 1) * (CELL_H + GAP_Y)
        _, color, ink = MOODS[moods[date] - 1] if date in moods else ("", FUTURE if date > today else EMPTY, INK)
        canvas.box(x, y, CELL_W, CELL_H, 6, color)
        done = hours.get(date.isoformat(), {})  # Serious on the left, fun on the right, sleep below.
        if done.get("serious"):
            canvas.text(f"{stats.in_hours(done['serious']):g}", x + 5, y + 18, 14, ink, bold=True)
        if done.get("fun"):
            canvas.text(f"{stats.in_hours(done['fun']):g}", x + CELL_W - 5, y + 18, 14, ink, "rs", bold=True)
        if night := nights.get(date.isoformat()):
            canvas.text(f"{stats.in_hours(night['minutes']):g}", x + CELL_W / 2, y + 34, 14, ink, "ms")
        date += datetime.timedelta(days=1)

    foot, x = GRID_Y + 31 * (CELL_H + GAP_Y) + 24, LEFT
    for name, color, _ in MOODS:
        canvas.box(x, foot, 20, 20, 5, color)
        x += 68 + canvas.text(name, x + 28, foot + 16, 18, INK)
    found, total = stats.moods_between(user, first, last), stats.total_hours(user, first, last)
    average = f"{found['average']:.1f}" if found["logged"] else "-"
    canvas.text(f"Logged: {found['logged']}   ·   Avg: {average}   ·   Streak: {stats.streak(user, today)}", LEFT, foot + 54, 21, MUTED)
    canvas.text(f"Hours done: {total['serious']:g} serious   ·   {total['fun']:g} fun   (in each day: serious left, fun right)",
                LEFT, foot + 88, 21, MUTED)
    slept = stats.sleep_between(user, first, last)
    average = f"{slept['average']:g}" if slept["nights"] else "-"
    canvas.text(f"Hours of sleep: {average} on average   ·   Nights: {slept['nights']}   (in each day: below the others)",
                LEFT, foot + 122, 21, MUTED)
    return canvas.png()
