# Changelog

All notable changes to The Solar Ordinal Calendar CLI are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
