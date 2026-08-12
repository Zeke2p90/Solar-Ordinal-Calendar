# Changelog

All notable changes to The Solar Ordinal Calendar CLI are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-08-12

### Changed

- **Breaking:** Week runs Sunday–Saturday and always matches the civil weekday (no intrinsic Mon–Sun reset)
- **Breaking:** Annualis and Leap Day are absorbed into Trece (Trece 29 / Trece 30) instead of sitting outside the monthly grid
- Months 1–12 remain 28 days; Trece is 29 days (common) or 30 days (leap)
- `--grid` uses a Sunday–Saturday layout; Trece labels day 29 as `A29` and day 30 as `L30`
- Default display shows Gregorian first, Solar Ordinal (e.g. `Tuesday, Trece 29 [Annualis]`), cycle day, and year progress
- Added public `convert_gregorian_to_solar()` API

## [1.1.2] - 2026-08-11

### Changed

- Live clock updates in place (cursor-up + line rewrite) instead of clearing and reprinting the whole screen each second
- Cursor is hidden while the live clock ticks; restored on exit

## [1.1.1] - 2026-08-11

### Fixed

- Default `python solar.py` (and `--clock`) keep running and update every second instead of exiting after one snapshot
- Live mode still works in consoles that report `isatty()` as false (common on Windows/Cursor)

### Added

- `--once` to print the current Solar date and clock once, then exit

## [1.1.0] - 2026-08-11

### Added

- Local clock on the default today view (12-hour time and timezone when available)
- Midnight progress bar toward the next civil midnight (the Solar date flip)
- `--clock` live updating display in a terminal; prints once when piped

## [1.0.0] - 2026-08-11

### Added

- Initial command-line interface (`solar.py`) using Python's built-in `argparse`
- Today view: Solar Ordinal date, Gregorian date, cycle day (`Day 234 / 365`), and Annualis progress bar
- `--grid [MONTH]` ASCII 28-day Monday–Sunday calendar (highlights today when applicable)
- `--convert YYYY-MM-DD` Gregorian → Solar Ordinal conversion
- Core calendar: December 21 local-midnight anchor, 13 × 28 grid, Annualis, Leap Day
- 128-year leap rule (leap every 4 years, skip every 128th year)
- Month names Primary–Denary, Once, Doce, Trece
- Unit tests (`test_solar.py`)
