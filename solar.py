#!/usr/bin/env python3
"""The Solar Ordinal Calendar -- command-line interface.

A 13-month civil calendar anchored to local midnight on December 21
(the calendar day of the Southern Solstice). Each month is exactly 28
days (Monday-Sunday). Day 365 is Annualis; day 366 is Leap Day under
the 128-year leap rule.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from datetime import date, datetime, time as dt_time, timedelta
from typing import Optional, Sequence

__version__ = "1.1.2"

MONTHS: tuple[str, ...] = (
    "Primary",
    "Secondary",
    "Tertiary",
    "Quaternary",
    "Quinary",
    "Senary",
    "Septenary",
    "Octonary",
    "Nonary",
    "Denary",
    "Once",
    "Doce",
    "Trece",
)

WEEKDAYS: tuple[str, ...] = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

DAYS_PER_MONTH = 28
MONTHS_IN_YEAR = 13
GRID_DAYS = DAYS_PER_MONTH * MONTHS_IN_YEAR  # 364
ANNUALIS_DOY = 365
LEAP_DAY_DOY = 366

_MONTH_LOOKUP = {name.lower(): name for name in MONTHS}


# ---------------------------------------------------------------------------
# Calendar core
# ---------------------------------------------------------------------------


def is_leap_year(solar_year: int) -> bool:
    """Return True if *solar_year* has a Leap Day.

    128-year rule: leap every 4 years, except every 128th year.
    """
    return solar_year % 4 == 0 and solar_year % 128 != 0


def year_length(solar_year: int) -> int:
    """Number of days in Solar year *solar_year* (365 or 366)."""
    return LEAP_DAY_DOY if is_leap_year(solar_year) else ANNUALIS_DOY


def solar_year_start(solar_year: int) -> date:
    """Gregorian date of Primary 1 for Solar year *solar_year*.

    Primary 1 is always local midnight on December 21 of Gregorian
    year ``solar_year - 1``.
    """
    gregorian_year = solar_year - 1
    if gregorian_year < 1:
        raise ValueError(
            f"Solar year {solar_year} starts before the supported "
            "Gregorian range (year 1)."
        )
    if gregorian_year > 9999:
        raise ValueError(
            f"Solar year {solar_year} starts after the supported "
            "Gregorian range (year 9999)."
        )
    return date(gregorian_year, 12, 21)


def solar_year_of(gregorian: date) -> int:
    """Solar year containing *gregorian*.

    December 21-31 belong to the *next* Solar year, so Solar year Y
    covers Dec 21 (Y-1) through Dec 20 (Y) (or Dec 21 (Y) on Leap Day
    years that also contain February 29).
    """
    if gregorian >= date(gregorian.year, 12, 21):
        return gregorian.year + 1
    return gregorian.year


def day_of_year(gregorian: date, solar_year: Optional[int] = None) -> int:
    """1-based day of the Solar year for *gregorian*."""
    year = solar_year if solar_year is not None else solar_year_of(gregorian)
    start = solar_year_start(year)
    return (gregorian - start).days + 1


@dataclass(frozen=True)
class SolarDate:
    """A date in the Solar Ordinal Calendar."""

    year: int
    day_of_year: int
    month: Optional[str]
    day: Optional[int]
    is_annualis: bool
    is_leap_day: bool

    @property
    def weekday(self) -> Optional[str]:
        """Solar weekday (Monday-Sunday), or None for capstone days."""
        if self.day is None:
            return None
        return WEEKDAYS[(self.day - 1) % 7]

    def formatted(self, *, weekday: bool = True) -> str:
        if self.is_annualis:
            return f"Annualis, {self.year}"
        if self.is_leap_day:
            return f"Leap Day, {self.year}"
        label = f"{self.month} {self.day}, {self.year}"
        if weekday and self.weekday:
            return f"{self.weekday}, {label}"
        return label

    def __str__(self) -> str:
        return self.formatted()


def solar_date_from_parts(year: int, doy: int) -> SolarDate:
    """Build a SolarDate from a Solar year and 1-based day-of-year."""
    if doy < 1:
        raise ValueError(f"Day of year must be >= 1, got {doy}.")

    if doy == ANNUALIS_DOY:
        return SolarDate(
            year=year,
            day_of_year=doy,
            month=None,
            day=None,
            is_annualis=True,
            is_leap_day=False,
        )
    if doy >= LEAP_DAY_DOY:
        return SolarDate(
            year=year,
            day_of_year=doy,
            month=None,
            day=None,
            is_annualis=False,
            is_leap_day=True,
        )

    index = (doy - 1) // DAYS_PER_MONTH
    if index >= MONTHS_IN_YEAR:
        raise ValueError(f"Day of year {doy} is outside the Solar grid.")
    day = (doy - 1) % DAYS_PER_MONTH + 1
    return SolarDate(
        year=year,
        day_of_year=doy,
        month=MONTHS[index],
        day=day,
        is_annualis=False,
        is_leap_day=False,
    )


def gregorian_to_solar(gregorian: date) -> SolarDate:
    """Convert a Gregorian date to its Solar Ordinal equivalent."""
    year = solar_year_of(gregorian)
    doy = day_of_year(gregorian, year)
    return solar_date_from_parts(year, doy)


def resolve_month(name: str) -> str:
    """Resolve a month name (case-insensitive, unique prefix allowed)."""
    key = name.strip().lower()
    if not key:
        raise ValueError("Month name must not be empty.")

    if key in _MONTH_LOOKUP:
        return _MONTH_LOOKUP[key]

    matches = [month for month in MONTHS if month.lower().startswith(key)]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(
            f"Ambiguous month '{name}'. Could be: {', '.join(matches)}."
        )
    raise ValueError(
        f"Unknown month '{name}'. Valid months: {', '.join(MONTHS)}."
    )


def month_index(name: str) -> int:
    """0-based index of a canonical month name."""
    return MONTHS.index(name)


# ---------------------------------------------------------------------------
# Presentation
# ---------------------------------------------------------------------------


def _supports_unicode() -> bool:
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        "█░".encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def progress_bar(current: int, total: int, width: int = 28) -> str:
    """ASCII/Unicode progress bar for *current* / *total*."""
    if total <= 0:
        ratio = 0.0
    else:
        ratio = max(0.0, min(float(current) / float(total), 1.0))
    filled = int(round(ratio * width))
    filled = max(0, min(width, filled))
    if _supports_unicode():
        bar = "█" * filled + "░" * (width - filled)
    else:
        bar = "#" * filled + "-" * (width - filled)
    return f"[{bar}] {ratio:6.1%}"


def format_gregorian(gregorian: date) -> str:
    """Platform-safe long Gregorian date (no %-d / %#d)."""
    weekday = gregorian.strftime("%A")
    month = gregorian.strftime("%B")
    return f"{weekday}, {month} {gregorian.day}, {gregorian.year}"


def local_now() -> datetime:
    """Timezone-aware current local time."""
    return datetime.now().astimezone()


def _tz_label(moment: datetime) -> str:
    """Short timezone label: EDT-style abbreviation, else UTC offset."""
    name = moment.tzname()
    if name and len(name) <= 5 and " " not in name:
        return name
    offset = moment.utcoffset()
    if offset is None:
        return name or ""
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    total_minutes = abs(total_minutes)
    hours, minutes = divmod(total_minutes, 60)
    if minutes:
        return f"UTC{sign}{hours}:{minutes:02d}"
    return f"UTC{sign}{hours}"


def format_local_time(moment: datetime, *, seconds: bool = True) -> str:
    """Platform-safe 12-hour local time, optionally with timezone name."""
    hour = moment.hour % 12 or 12
    ampm = "AM" if moment.hour < 12 else "PM"
    if seconds:
        stamp = f"{hour}:{moment.minute:02d}:{moment.second:02d} {ampm}"
    else:
        stamp = f"{hour}:{moment.minute:02d} {ampm}"
    label = _tz_label(moment)
    if label:
        return f"{stamp} {label}"
    return stamp


def midnight_progress(moment: datetime) -> tuple[float, float]:
    """Elapsed and total seconds from local midnight to the next midnight.

    Uses the actual next civil midnight so DST 23/25-hour days stay accurate.
    """
    tz = moment.tzinfo
    start = datetime.combine(moment.date(), dt_time.min, tzinfo=tz)
    end = datetime.combine(moment.date() + timedelta(days=1), dt_time.min, tzinfo=tz)
    total = (end - start).total_seconds()
    elapsed = (moment - start).total_seconds()
    if total <= 0:
        return 0.0, 1.0
    elapsed = max(0.0, min(elapsed, total))
    return elapsed, total


def render_today(gregorian: date, *, now: Optional[datetime] = None) -> str:
    solar = gregorian_to_solar(gregorian)
    length = max(year_length(solar.year), solar.day_of_year)
    toward = min(solar.day_of_year, ANNUALIS_DOY)
    lines = [
        "The Solar Ordinal Calendar",
        "=" * 40,
    ]
    if now is not None:
        lines.append(f"Clock:      {format_local_time(now)}")
    lines.extend(
        [
            f"Solar:      {solar.formatted()}",
            f"Gregorian:  {format_gregorian(gregorian)}",
            f"Cycle:      Day {solar.day_of_year} / {length}",
            "",
            "Toward Annualis:",
            progress_bar(toward, ANNUALIS_DOY),
        ]
    )
    if now is not None:
        elapsed, total = midnight_progress(now)
        lines.extend(
            [
                "",
                "Toward Midnight:",
                progress_bar(int(elapsed), int(total) if total else 1),
            ]
        )
    if solar.is_annualis:
        lines.append("")
        lines.append("Today is Annualis - the Year-End Solstice Holiday.")
    elif solar.is_leap_day:
        lines.append("")
        lines.append("Today is Leap Day - the intercalary day outside the grid.")
    elif is_leap_year(solar.year):
        lines.append("")
        lines.append(f"Solar {solar.year} is a leap year (128-year rule).")
    return "\n".join(lines)


def render_conversion(gregorian: date) -> str:
    solar = gregorian_to_solar(gregorian)
    length = max(year_length(solar.year), solar.day_of_year)
    lines = [
        "Gregorian -> Solar Ordinal",
        "=" * 40,
        f"Gregorian:  {format_gregorian(gregorian)}  ({gregorian.isoformat()})",
        f"Solar:      {solar.formatted()}",
        f"Cycle:      Day {solar.day_of_year} / {length}",
    ]
    if solar.month and solar.day is not None:
        lines.append(f"Grid:       {solar.month} {solar.day} (week starts Monday)")
    elif solar.is_annualis:
        lines.append("Capstone:   Annualis (Year-End Solstice Holiday)")
    elif solar.is_leap_day:
        lines.append("Capstone:   Leap Day (intercalary, outside the weekly grid)")
    return "\n".join(lines)


def render_grid(
    month_name: str,
    solar_year: int,
    *,
    today: Optional[date] = None,
) -> str:
    """Return an ASCII 28-day Monday-Sunday grid for *month_name*."""
    canonical = resolve_month(month_name)

    today_solar: Optional[SolarDate] = None
    highlight_day: Optional[int] = None
    if today is not None:
        today_solar = gregorian_to_solar(today)
        if (
            today_solar.year == solar_year
            and today_solar.month == canonical
            and today_solar.day is not None
        ):
            highlight_day = today_solar.day

    weekday_labels = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
    header = "".join(f"{label:>4}" for label in weekday_labels)
    title = f"{canonical} {solar_year}"
    lines = [
        title.center(len(header)),
        header,
    ]

    for week in range(4):
        cells = []
        for offset in range(7):
            day = week * 7 + offset + 1
            if highlight_day == day:
                cells.append(f"[{day:2d}]")
            else:
                cells.append(f" {day:2d} ")
        lines.append("".join(cells))

    if highlight_day is not None and today_solar is not None:
        lines.append("")
        lines.append(f"Today: {today_solar.formatted(weekday=True)}")
    elif today_solar is not None and today_solar.year == solar_year:
        if today_solar.is_annualis or today_solar.is_leap_day:
            lines.append("")
            lines.append(
                f"Today is {today_solar.formatted(weekday=False)} "
                "(outside the weekly grid)."
            )

    if canonical == "Trece":
        leap = " and Leap Day" if is_leap_year(solar_year) else ""
        lines.append("")
        lines.append(f"After Trece 28: Annualis{leap}.")

    return "\n".join(lines)


def parse_gregorian(text: str) -> date:
    """Parse a YYYY-MM-DD Gregorian date string."""
    text = text.strip()
    try:
        parts = text.split("-")
        if len(parts) != 3:
            raise ValueError
        year, month, day = (int(p) for p in parts)
        return date(year, month, day)
    except ValueError as exc:
        raise ValueError(
            f"Invalid Gregorian date '{text}'. Use YYYY-MM-DD (e.g. 2026-08-11)."
        ) from exc


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solar.py",
        description=(
            "The Solar Ordinal Calendar: a 13x28 civil calendar anchored to "
            "December 21 (Southern Solstice day) at local midnight."
        ),
        epilog=(
            "Months: Primary, Secondary, Tertiary, Quaternary, Quinary, "
            "Senary, Septenary, Octonary, Nonary, Denary, Once, Doce, Trece. "
            "Capstones: Annualis (day 365), Leap Day (day 366)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"The Solar Ordinal Calendar {__version__}",
    )
    exclusive = parser.add_mutually_exclusive_group()
    exclusive.add_argument(
        "--grid",
        nargs="?",
        const="__CURRENT__",
        metavar="MONTH",
        help=(
            "Print the 28-day Monday-Sunday grid for MONTH (e.g. Nonary). "
            "Omit MONTH to show the current Solar month."
        ),
    )
    exclusive.add_argument(
        "--convert",
        metavar="YYYY-MM-DD",
        help="Convert a Gregorian date to its Solar Ordinal equivalent.",
    )
    exclusive.add_argument(
        "--clock",
        action="store_true",
        help=(
            "Live local clock with Solar date and midnight progress "
            "(same as the default command). Updates every second; Ctrl+C to exit."
        ),
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print the current Solar date and clock once, then exit.",
    )
    return parser


def _should_run_live_clock() -> bool:
    """Run the ticking clock unless stdout is captured or redirected to a file.

    Cursor/Windows consoles sometimes report isatty() as False even when they
    are interactive; those still tick. Disk redirects and dummy streams (tests)
    print a single snapshot.
    """
    stream = sys.stdout
    isatty = getattr(stream, "isatty", None)
    if not callable(isatty):
        return False
    try:
        if isatty():
            return True
    except Exception:
        return False

    try:
        fd = stream.fileno()
    except (AttributeError, OSError, ValueError):
        return False

    if sys.platform == "win32":
        try:
            import ctypes
            import msvcrt

            handle = msvcrt.get_osfhandle(fd)
            file_type = ctypes.windll.kernel32.GetFileType(handle)
            if file_type == 1:  # FILE_TYPE_DISK
                return False
            return True
        except Exception:
            return True
    return True


def _enable_windows_ansi() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except (AttributeError, OSError, ValueError):
        return


def render_clock_frame(now: Optional[datetime] = None) -> str:
    moment = now if now is not None else local_now()
    return render_today(moment.date(), now=moment)


def live_clock_lines(now: Optional[datetime] = None) -> list[str]:
    """Lines shown by the live clock, including the exit hint."""
    return render_clock_frame(now).splitlines() + [
        "",
        "Live clock. Ctrl+C to exit.",
    ]


def _write_live_lines(lines: Sequence[str], *, previous_count: int = 0) -> int:
    """Print or in-place rewrite *lines*; return the displayed line count.

    On later ticks the cursor moves up to the first line of the previous frame
    and each line is overwritten with clear-to-end, so only changed cells
    visibly update instead of clearing the whole screen.
    """
    out = sys.stdout
    if previous_count > 0:
        out.write(f"\033[{previous_count}A")

    for line in lines:
        out.write("\r\033[2K")
        out.write(line)
        out.write("\n")

    leftover = previous_count - len(lines)
    for _ in range(max(0, leftover)):
        out.write("\r\033[2K\n")
    if leftover > 0:
        out.write(f"\033[{leftover}A")

    out.flush()
    return len(lines)


def _sleep_until_next_second() -> None:
    now = time.time()
    delay = 1.0 - (now % 1.0)
    if delay < 0.05:
        delay += 1.0
    time.sleep(delay)


def run_live_clock(*, once: bool = False) -> int:
    if once or not _should_run_live_clock():
        print(render_clock_frame())
        return 0

    _enable_windows_ansi()
    previous_count = 0
    cursor_hidden = False
    try:
        sys.stdout.write("\033[?25l")  # hide cursor while ticking
        sys.stdout.flush()
        cursor_hidden = True
        while True:
            lines = live_clock_lines()
            previous_count = _write_live_lines(lines, previous_count=previous_count)
            _sleep_until_next_second()
    except KeyboardInterrupt:
        sys.stdout.write("\n")
        return 0
    except BrokenPipeError:
        return 0
    finally:
        if cursor_hidden:
            try:
                sys.stdout.write("\033[?25h")
                sys.stdout.flush()
            except Exception:
                pass


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    now = local_now()
    today = now.date()

    try:
        if args.convert:
            gregorian = parse_gregorian(args.convert)
            print(render_conversion(gregorian))
            return 0

        if args.grid is not None:
            today_solar = gregorian_to_solar(today)
            if args.grid == "__CURRENT__":
                if today_solar.month is None:
                    print(
                        f"Today is {today_solar.formatted(weekday=False)} "
                        "(outside the weekly grid).",
                        file=sys.stderr,
                    )
                    month = "Trece"
                    print(
                        "Showing Trece, the last month of the Solar year.\n",
                        file=sys.stderr,
                    )
                else:
                    month = today_solar.month
            else:
                month = args.grid
            print(render_grid(month, today_solar.year, today=today))
            return 0

        return run_live_clock(once=args.once)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
