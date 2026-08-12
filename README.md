# The Solar Ordinal Calendar

A Python command-line calendar that keeps civil time in step with the Southern Solstice.

Primary 1 always falls on **December 21 at 00:00:00 local time**. The date flips at midnight so the Solar day and the civil day stay aligned. The 7-day week runs **Sunday through Saturday without pause** and always matches the real-world weekday.

```
python solar.py          # live clock; Ctrl+C to exit
python solar.py --once   # snapshot
```

```
The Solar Ordinal Calendar
========================================
Clock:      12:31:00 AM UTC-4
Gregorian:  Wednesday, August 12, 2026
Solar:      Wednesday, Nonary 11, 2026
Cycle:      Day 235 / 365

Year Progress:
[██████████████████░░░░░░░░░░]  64.4%

Toward Midnight:
[----------------------------]   0.1%
```

## How the calendar works

### Astronomical anchor

Each Solar year **Y** begins at local midnight on Gregorian **21 December Y−1** (the calendar day of the Southern Solstice). December 21–31 therefore belong to the *next* Solar year. Solar 2026 runs from 21 December 2025 through 20 December 2026.

### Continuous week

Weekdays never reset at month boundaries and never skip for holidays. Solar weekday == civil weekday (Sunday–Saturday).

### Month structure

| Months | Length |
|---|---|
| Primary through Doce (1–12) | Exactly 28 days each (336 days) |
| Trece (13), common year | 29 days — **Trece 29 = Annualis** (365 total) |
| Trece (13), leap year | 30 days — **Trece 29 = Annualis**, **Trece 30 = Leap Day** (366 total) |

Annualis and Leap Day are part of Trece, not days outside the calendar.

### Leap year rule (128-year rule)

```text
leap = (year % 4 == 0) and (year % 128 != 0)
```

Examples: 2024 is a leap year; 2026 is not; 2048 (a 128th year) is skipped.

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
python solar.py --grid Nonary   Sunday-Saturday ASCII grid (28 days; Trece shows A29/L30)
python solar.py --grid          Grid for the current Solar month
python solar.py --convert 2024-12-20
python solar.py --help
python solar.py --version
```

Month names are case-insensitive. Unique prefixes work (`--grid sep` → Septenary).

### Convert any Gregorian date

```text
python solar.py --convert 2026-12-20
```

```
Gregorian -> Solar Ordinal
========================================
Gregorian:  Sunday, December 20, 2026  (2026-12-20)
Solar:      Sunday, Trece 29 [Annualis], 2026
Cycle:      Day 365 / 365
Weekday:    Sunday (continuous civil week, Sunday-Saturday)
Note:       Trece 29 is Annualis (Year-End Solstice Holiday)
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
