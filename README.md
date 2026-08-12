# The Solar Ordinal Calendar

A Python command-line calendar that keeps civil time in step with the Southern Solstice.

Primary 1 always falls on **December 21 at 00:00:00 local time**. The date flips at midnight so the Solar day and the civil day stay aligned — no astronomical ephemeris, no UTC offset math, no mid-day year changes.

```
python solar.py          # live clock; Ctrl+C to exit
python solar.py --once   # snapshot
```

```
The Solar Ordinal Calendar
========================================
Clock:      11:07:42 PM EDT
Solar:      Wednesday, Nonary 10, 2026
Gregorian:  Tuesday, August 11, 2026
Cycle:      Day 234 / 365

Toward Annualis:
[██████████████████░░░░░░░░░░]  64.1%

Toward Midnight:
[##########################--]  96.4%
```

## How the calendar works

### Astronomical anchor

Each Solar year **Y** begins at local midnight on Gregorian **21 December Y−1** (the calendar day of the Southern Solstice). December 21–31 therefore belong to the *next* Solar year. Solar 2026 runs from 21 December 2025 through 20 December 2026.

### Grid

| | Count |
|---|---|
| Months | 13 |
| Days per month | 28 (exactly 4 weeks, Monday–Sunday) |
| Grid days | 364 |
| Capstone days | Annualis (365), Leap Day (366) |

Every month starts on **Monday** and ends on **Sunday**. Weekdays are intrinsic to the Solar grid; they do not have to match Gregorian weekdays.

### Capstone days (outside the weekly grid)

| Day of year | Name | Role |
|---|---|---|
| 365 | **Annualis** | Year-end solstice holiday |
| 366 | **Leap Day** | Intercalary day in leap years |

Neither day has a weekday.

### Leap year rule (128-year rule)

Leap Day occurs every 4 years, **except every 128th year**:

```text
leap = (year % 4 == 0) and (year % 128 != 0)
```

Examples: 2024 is a leap year; 2026 is not; 2048 (a 128th year) is skipped.

Because Primary 1 is fixed to December 21 every year, February 29 — when it exists — falls *inside* a month (usually Tertiary), and Leap Day is the extra civil day at the end of the year (20 December in a Gregorian leap year).

### Month names

| # | Name | # | Name |
|---|---|---|---|
| 1 | Primary | 8 | Octonary |
| 2 | Secondary | 9 | Nonary |
| 3 | Tertiary | 10 | Denary |
| 4 | Quaternary | 11 | Once |
| 5 | Quinary | 12 | Doce |
| 6 | Senary | 13 | Trece |
| 7 | Septenary | | |

## Requirements

- Python 3.9+
- No third-party packages (stdlib only: `argparse`, `datetime`)

## Usage

```text
python solar.py                 Live clock + Solar date; updates in place (Ctrl+C to exit)
python solar.py --once          Print current date and time once, then exit
python solar.py --clock         Same live clock as the default command
python solar.py --grid Nonary   28-day ASCII grid for that month (current Solar year)
python solar.py --grid          Grid for the current Solar month
python solar.py --convert 2024-12-20
python solar.py --help
python solar.py --version
```

Month names are case-insensitive. Unique prefixes work (`--grid sep` → Septenary).

### Convert any Gregorian date

```text
python solar.py --convert 2025-12-21
```

```
Gregorian -> Solar Ordinal
========================================
Gregorian:  Sunday, December 21, 2025  (2025-12-21)
Solar:      Monday, Primary 1, 2026
Cycle:      Day 1 / 365
Grid:       Primary 1 (week starts Monday)
```

## Development

```text
python -m unittest test_solar.py -v
```

## Project layout

| File | Purpose |
|---|---|
| `solar.py` | Calendar engine and CLI |
| `test_solar.py` | Unit tests |
| `CHANGELOG.md` | Release history |
| `LICENSE` | MIT License |

## License

MIT. See [LICENSE](LICENSE).
