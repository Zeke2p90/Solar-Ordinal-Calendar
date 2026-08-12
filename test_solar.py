#!/usr/bin/env python3
"""Unit tests for The Solar Ordinal Calendar."""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, datetime, timedelta, timezone

import solar


class LeapRuleTests(unittest.TestCase):
    def test_common_years(self) -> None:
        for year in (2025, 2026, 2027, 2029, 1, 99):
            self.assertFalse(solar.is_leap_year(year), year)
            self.assertEqual(solar.year_length(year), 365, year)

    def test_ordinary_leap_years(self) -> None:
        for year in (2024, 2028, 4, 8, 132, 1900, 2000):
            self.assertTrue(solar.is_leap_year(year), year)
            self.assertEqual(solar.year_length(year), 366, year)

    def test_128th_years_are_skipped(self) -> None:
        for year in (128, 256, 512, 1024, 2048):
            self.assertFalse(solar.is_leap_year(year), year)
            self.assertEqual(solar.year_length(year), 365, year)


class AnchorAndConversionTests(unittest.TestCase):
    def test_primary_1_is_december_21(self) -> None:
        self.assertEqual(solar.solar_year_start(2026), date(2025, 12, 21))
        converted = solar.gregorian_to_solar(date(2025, 12, 21))
        self.assertEqual(converted.year, 2026)
        self.assertEqual(converted.month, "Primary")
        self.assertEqual(converted.day, 1)
        self.assertEqual(converted.weekday, "Monday")
        self.assertEqual(converted.day_of_year, 1)

    def test_december_22_is_primary_2_tuesday(self) -> None:
        converted = solar.gregorian_to_solar(date(2025, 12, 22))
        self.assertEqual(converted.formatted(weekday=True), "Tuesday, Primary 2, 2026")

    def test_august_11_2026_is_day_234_nonary_10(self) -> None:
        converted = solar.gregorian_to_solar(date(2026, 8, 11))
        self.assertEqual(converted.year, 2026)
        self.assertEqual(converted.month, "Nonary")
        self.assertEqual(converted.day, 10)
        self.assertEqual(converted.day_of_year, 234)
        self.assertEqual(converted.weekday, "Wednesday")
        self.assertFalse(converted.is_annualis)
        self.assertFalse(converted.is_leap_day)

    def test_annualis_non_leap(self) -> None:
        converted = solar.gregorian_to_solar(date(2026, 12, 20))
        self.assertTrue(converted.is_annualis)
        self.assertEqual(converted.day_of_year, 365)
        self.assertIsNone(converted.weekday)
        self.assertEqual(str(converted), "Annualis, 2026")

    def test_next_year_starts_on_december_21(self) -> None:
        converted = solar.gregorian_to_solar(date(2026, 12, 21))
        self.assertEqual(converted.year, 2027)
        self.assertEqual(converted.month, "Primary")
        self.assertEqual(converted.day, 1)

    def test_leap_year_2024_capstones(self) -> None:
        annualis = solar.gregorian_to_solar(date(2024, 12, 19))
        leap_day = solar.gregorian_to_solar(date(2024, 12, 20))
        self.assertTrue(annualis.is_annualis)
        self.assertEqual(annualis.day_of_year, 365)
        self.assertTrue(leap_day.is_leap_day)
        self.assertEqual(leap_day.day_of_year, 366)
        self.assertEqual(str(leap_day), "Leap Day, 2024")

    def test_february_29_falls_inside_the_grid(self) -> None:
        converted = solar.gregorian_to_solar(date(2024, 2, 29))
        self.assertEqual(converted.year, 2024)
        self.assertIsNotNone(converted.month)
        self.assertFalse(converted.is_annualis)
        self.assertFalse(converted.is_leap_day)
        self.assertEqual(converted.day_of_year, 71)
        self.assertEqual(converted.month, "Tertiary")
        self.assertEqual(converted.day, 15)

    def test_month_boundaries(self) -> None:
        start = date(2025, 12, 21)
        primary_28 = solar.gregorian_to_solar(start)
        self.assertEqual(primary_28.month, "Primary")
        self.assertEqual(primary_28.day, 1)

        day_28 = solar.solar_date_from_parts(2026, 28)
        self.assertEqual(day_28.month, "Primary")
        self.assertEqual(day_28.day, 28)
        self.assertEqual(day_28.weekday, "Sunday")

        day_29 = solar.solar_date_from_parts(2026, 29)
        self.assertEqual(day_29.month, "Secondary")
        self.assertEqual(day_29.day, 1)
        self.assertEqual(day_29.weekday, "Monday")

        trece_28 = solar.solar_date_from_parts(2026, 364)
        self.assertEqual(trece_28.month, "Trece")
        self.assertEqual(trece_28.day, 28)
        self.assertEqual(trece_28.weekday, "Sunday")

    def test_all_thirteen_months_cover_364_days(self) -> None:
        seen = []
        for doy in range(1, 365):
            converted = solar.solar_date_from_parts(2026, doy)
            self.assertIsNotNone(converted.month)
            self.assertIsNotNone(converted.day)
            seen.append(converted.month)
        self.assertEqual(seen[0], "Primary")
        self.assertEqual(seen[-1], "Trece")
        self.assertEqual(len(set(seen)), 13)


class MonthResolutionTests(unittest.TestCase):
    def test_case_insensitive_full_name(self) -> None:
        self.assertEqual(solar.resolve_month("nonary"), "Nonary")
        self.assertEqual(solar.resolve_month("TRECE"), "Trece")

    def test_unique_prefix(self) -> None:
        self.assertEqual(solar.resolve_month("sep"), "Septenary")
        self.assertEqual(solar.resolve_month("Qui"), "Quinary")

    def test_ambiguous_prefix_rejected(self) -> None:
        with self.assertRaises(ValueError):
            solar.resolve_month("s")

    def test_unknown_month_rejected(self) -> None:
        with self.assertRaises(ValueError):
            solar.resolve_month("October")

    def test_month_index(self) -> None:
        self.assertEqual(solar.month_index("Primary"), 0)
        self.assertEqual(solar.month_index("Trece"), 12)


class ParseAndDisplayTests(unittest.TestCase):
    def test_parse_gregorian(self) -> None:
        self.assertEqual(solar.parse_gregorian("2026-08-11"), date(2026, 8, 11))

    def test_parse_gregorian_rejects_bad_input(self) -> None:
        with self.assertRaises(ValueError):
            solar.parse_gregorian("08/11/2026")
        with self.assertRaises(ValueError):
            solar.parse_gregorian("2026-13-01")

    def test_progress_bar_bounds(self) -> None:
        empty = solar.progress_bar(0, 365, width=10)
        full = solar.progress_bar(365, 365, width=10)
        self.assertIn("0.0%", empty)
        self.assertIn("100.0%", full)

    def test_render_today_includes_cycle_and_progress(self) -> None:
        text = solar.render_today(date(2026, 8, 11))
        self.assertIn("Nonary 10, 2026", text)
        self.assertIn("Day 234 / 365", text)
        self.assertIn("Toward Annualis:", text)
        self.assertIn("August 11, 2026", text)
        self.assertNotIn("Clock:", text)

    def test_format_local_time(self) -> None:
        midnight = datetime(2026, 8, 11, 0, 5, 7)
        noon = datetime(2026, 8, 11, 12, 0, 0)
        evening = datetime(2026, 8, 11, 15, 30, 45)
        self.assertEqual(solar.format_local_time(midnight), "12:05:07 AM")
        self.assertEqual(solar.format_local_time(noon, seconds=False), "12:00 PM")
        self.assertEqual(solar.format_local_time(evening), "3:30:45 PM")

        edt = timezone(timedelta(hours=-4), name="EDT")
        verbose = timezone(timedelta(hours=-4), name="Eastern Daylight Time")
        self.assertEqual(
            solar.format_local_time(datetime(2026, 8, 11, 15, 30, 45, tzinfo=edt)),
            "3:30:45 PM EDT",
        )
        self.assertEqual(
            solar.format_local_time(datetime(2026, 8, 11, 15, 30, 45, tzinfo=verbose)),
            "3:30:45 PM UTC-4",
        )

    def test_midnight_progress_midday(self) -> None:
        noon = datetime(2026, 8, 11, 12, 0, 0)
        elapsed, total = solar.midnight_progress(noon)
        self.assertEqual(total, 24 * 3600)
        self.assertEqual(elapsed, 12 * 3600)

    def test_render_today_with_clock(self) -> None:
        now = datetime(2026, 8, 11, 15, 30, 45)
        text = solar.render_today(now.date(), now=now)
        self.assertIn("Clock:      3:30:45 PM", text)
        self.assertIn("Toward Midnight:", text)
        self.assertIn("Nonary 10, 2026", text)

    def test_render_conversion_annualis(self) -> None:
        text = solar.render_conversion(date(2026, 12, 20))
        self.assertIn("Annualis, 2026", text)
        self.assertIn("Capstone", text)

    def test_render_grid_nonary(self) -> None:
        text = solar.render_grid("Nonary", 2026, today=date(2026, 8, 11))
        self.assertIn("Nonary 2026", text)
        self.assertIn("Mo", text)
        self.assertIn("[10]", text)
        self.assertIn("Today:", text)

    def test_render_grid_trece_footer(self) -> None:
        text = solar.render_grid("Trece", 2026)
        self.assertIn("After Trece 28: Annualis.", text)
        leap_text = solar.render_grid("Trece", 2024)
        self.assertIn("Annualis and Leap Day", leap_text)


class CliTests(unittest.TestCase):
    def test_convert_flag(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main(["--convert", "2026-08-11"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Nonary 10, 2026", output)
        self.assertIn("Day 234 / 365", output)

    def test_grid_flag(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main(["--grid", "Primary"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Primary", output)
        self.assertIn(" 28 ", output)

    def test_convert_invalid_date(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = solar.main(["--convert", "not-a-date"])
        self.assertEqual(code, 2)
        self.assertIn("error:", stderr.getvalue())

    def test_unknown_grid_month(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = solar.main(["--grid", "Smarch"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown month", stderr.getvalue())

    def test_clock_flag_prints_once_when_stdout_captured(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main(["--clock"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Clock:", output)
        self.assertIn("Toward Midnight:", output)
        self.assertIn("Toward Annualis:", output)

    def test_default_view_includes_clock_when_captured(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main([])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Clock:", output)
        self.assertIn("Toward Midnight:", output)

    def test_once_flag_prints_snapshot(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main(["--once"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Clock:", output)
        self.assertNotIn("Live clock.", output)

    def test_should_run_live_clock_false_for_stringio(self) -> None:
        buffer = io.StringIO()
        original = sys.stdout
        try:
            sys.stdout = buffer
            self.assertFalse(solar._should_run_live_clock())
        finally:
            sys.stdout = original

    def test_live_clock_lines_include_hint(self) -> None:
        now = datetime(2026, 8, 11, 15, 30, 45)
        lines = solar.live_clock_lines(now)
        self.assertTrue(any(line.startswith("Clock:") for line in lines))
        self.assertEqual(lines[-1], "Live clock. Ctrl+C to exit.")

    def test_write_live_lines_rewrites_in_place(self) -> None:
        buffer = io.StringIO()
        original = sys.stdout
        try:
            sys.stdout = buffer
            first = ["a", "b"]
            count = solar._write_live_lines(first, previous_count=0)
            self.assertEqual(count, 2)
            self.assertEqual(buffer.getvalue(), "\r\033[2Ka\n\r\033[2Kb\n")

            buffer.seek(0)
            buffer.truncate(0)
            second = ["aa", "bb", "cc"]
            count = solar._write_live_lines(second, previous_count=2)
            text = buffer.getvalue()
            self.assertEqual(count, 3)
            self.assertTrue(text.startswith("\033[2A"))
            self.assertIn("\r\033[2Kaa\n", text)
            self.assertIn("\r\033[2Kbb\n", text)
            self.assertIn("\r\033[2Kcc\n", text)
        finally:
            sys.stdout = original

    def test_write_live_lines_clears_leftover_rows(self) -> None:
        buffer = io.StringIO()
        original = sys.stdout
        try:
            sys.stdout = buffer
            count = solar._write_live_lines(["only"], previous_count=3)
            text = buffer.getvalue()
            self.assertEqual(count, 1)
            self.assertTrue(text.startswith("\033[3A"))
            self.assertIn("\r\033[2Konly\n", text)
            self.assertEqual(text.count("\r\033[2K\n"), 2)
            self.assertTrue(text.endswith("\033[2A"))
        finally:
            sys.stdout = original


if __name__ == "__main__":
    unittest.main()
