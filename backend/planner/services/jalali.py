"""The Jalali (Solar Hijri) calendar, by the same rules browsers use for 1970 to 2100."""

import datetime

MONTHS = ["Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar",
          "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"]
# Years where the pattern of leap years starts over.
BREAKS = [-61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210, 1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178]


def _year(year):
    """The leap position of a Jalali year (0 means leap) and the day in March when it begins."""
    if not BREAKS[0] <= year < BREAKS[-1]:
        raise ValueError("That Jalali year is out of range.")
    gregorian, leaps, start = year + 621, -14, BREAKS[0]
    for end in BREAKS[1:]:
        jump = end - start
        if year < end:
            break
        leaps += jump // 33 * 8 + jump % 33 // 4
        start = end
    n = year - start
    leaps += n // 33 * 8 + (n % 33 + 3) // 4
    if jump % 33 == 4 and jump - n == 4:
        leaps += 1
    march = 20 + leaps - (gregorian // 4 - (gregorian // 100 + 1) * 3 // 4 - 150)
    if jump - n < 6:
        n = n - jump + (jump + 4) // 33 * 33
    leap = ((n + 1) % 33 - 1) % 4 if (n + 1) % 33 else 4
    return leap, datetime.date(gregorian, 3, march)


def month_length(year, month):
    return 31 if month <= 6 else 30 if month <= 11 or _year(year)[0] == 0 else 29


def to_gregorian(year, month, day):
    if not 1 <= month <= 12 or not 1 <= day <= month_length(year, month):
        raise ValueError("That day is not in the Jalali calendar.")
    return _year(year)[1] + datetime.timedelta(days=(month - 1) * 31 - max(0, month - 7) + day - 1)


def from_gregorian(date):
    year = date.year - 621
    if date < _year(year)[1]:
        year -= 1
    days = (date - _year(year)[1]).days
    if days < 186:
        return year, days // 31 + 1, days % 31 + 1
    return year, (days - 186) // 30 + 7, (days - 186) % 30 + 1


def key(date):
    """2026-12-31 becomes 1405-10-10."""
    return "{}-{:02}-{:02}".format(*from_gregorian(date))


def words(date):
    """2026-12-31 becomes 10 Dey 1405."""
    year, month, day = from_gregorian(date)
    return f"{day} {MONTHS[month - 1]} {year}"
