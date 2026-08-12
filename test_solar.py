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
            self.assertEqual(solar.trece_length(year), 29, year)

    def test_ordinary_leap_years(self) -> None:
        for year in (2024, 2028, 4, 8, 132, 1900, 2000):
            self.assertTrue(solar.is_leap_year(year), year)
            self.assertEqual(solar.year_length(year), 366, year)
            self.assertEqual(solar.trece_length(year), 30, year)

    def test_128th_years_are_skipped(self) -> None:
        for year in (128, 256, 512, 1024, 2048):
            self.assertFalse(solar.is_leap_year(year), year)
            self.assertEqual(solar.year_length(year), 365, year)


class AnchorAndConversionTests(unittest.TestCase):
    def test_primary_1_is_december_21_sunday(self) -> None:
        self.assertEqual(solar.solar_year_start(2026), date(2025, 12, 21))
        converted = solar.convert_gregorian_to_solar(date(2025, 12, 21))
        self.assertEqual(converted.year, 2026)
        self.assertEqual(converted.month, "Primary")
        self.assertEqual(converted.day, 1)
        self.assertEqual(converted.weekday, "Sunday")
        self.assertEqual(converted.day_of_year, 1)
        self.assertEqual(date(2025, 12, 21).strftime("%A"), "Sunday")

    def test_december_22_is_primary_2_monday(self) -> None:
        converted = solar.convert_gregorian_to_solar(date(2025, 12, 22))
        self.assertEqual(
            converted.formatted(weekday=True),
            "Monday, Primary 2, 2026",
        )

    def test_august_11_2026_is_tuesday_nonary_10(self) -> None:
        converted = solar.convert_gregorian_to_solar(date(2026, 8, 11))
        self.assertEqual(converted.year, 2026)
        self.assertEqual(converted.month, "Nonary")
        self.assertEqual(converted.day, 10)
        self.assertEqual(converted.day_of_year, 234)
        self.assertEqual(converted.weekday, "Tuesday")
        self.assertEqual(date(2026, 8, 11).strftime("%A"), "Tuesday")
        self.assertFalse(converted.is_annualis)
        self.assertFalse(converted.is_leap_day)

    def test_weekday_matches_civil_for_sample_range(self) -> None:
        start = date(2025, 12, 21)
        for offset in range(40):
            gregorian = start + timedelta(days=offset)
            solar_date = solar.convert_gregorian_to_solar(gregorian)
            self.assertEqual(solar_date.weekday, gregorian.strftime("%A"), gregorian)

    def test_annualis_is_trece_29(self) -> None:
        converted = solar.convert_gregorian_to_solar(date(2026, 12, 20))
        self.assertEqual(converted.month, "Trece")
        self.assertEqual(converted.day, 29)
        self.assertTrue(converted.is_annualis)
        self.assertFalse(converted.is_leap_day)
        self.assertEqual(converted.day_of_year, 365)
        self.assertEqual(converted.weekday, "Sunday")
        self.assertEqual(
            str(converted),
            "Sunday, Trece 29 [Annualis], 2026",
        )

    def test_next_year_starts_on_december_21(self) -> None:
        converted = solar.convert_gregorian_to_solar(date(2026, 12, 21))
        self.assertEqual(converted.year, 2027)
        self.assertEqual(converted.month, "Primary")
        self.assertEqual(converted.day, 1)
        self.assertEqual(converted.weekday, "Monday")

    def test_leap_year_trece_29_and_30(self) -> None:
        annualis = solar.convert_gregorian_to_solar(date(2024, 12, 19))
        leap_day = solar.convert_gregorian_to_solar(date(2024, 12, 20))
        self.assertEqual(annualis.month, "Trece")
        self.assertEqual(annualis.day, 29)
        self.assertTrue(annualis.is_annualis)
        self.assertEqual(annualis.day_of_year, 365)
        self.assertEqual(leap_day.month, "Trece")
        self.assertEqual(leap_day.day, 30)
        self.assertTrue(leap_day.is_leap_day)
        self.assertEqual(leap_day.day_of_year, 366)
        self.assertIn("[Leap Day]", str(leap_day))
        # Week continues through Annualis into Leap Day.
        self.assertEqual(
            (date(2024, 12, 20) - date(2024, 12, 19)).days,
            1,
        )
        expected_next = solar.WEEKDAYS[
            (solar.WEEKDAYS.index(annualis.weekday) + 1) % 7
        ]
        self.assertEqual(leap_day.weekday, expected_next)

    def test_february_29_falls_inside_a_regular_month(self) -> None:
        converted = solar.convert_gregorian_to_solar(date(2024, 2, 29))
        self.assertEqual(converted.year, 2024)
        self.assertNotEqual(converted.month, "Trece")
        self.assertFalse(converted.is_annualis)
        self.assertFalse(converted.is_leap_day)
        self.assertEqual(converted.day_of_year, 71)
        self.assertEqual(converted.month, "Tertiary")
        self.assertEqual(converted.day, 15)
        self.assertEqual(converted.weekday, "Thursday")

    def test_month_boundaries(self) -> None:
        primary_1 = solar.convert_gregorian_to_solar(date(2025, 12, 21))
        self.assertEqual(primary_1.month, "Primary")
        self.assertEqual(primary_1.day, 1)

        day_28 = solar.solar_date_from_parts(2026, 28)
        self.assertEqual(day_28.month, "Primary")
        self.assertEqual(day_28.day, 28)

        day_29 = solar.solar_date_from_parts(2026, 29)
        self.assertEqual(day_29.month, "Secondary")
        self.assertEqual(day_29.day, 1)

        trece_1 = solar.solar_date_from_parts(2026, solar.TRECE_START_DOY)
        self.assertEqual(trece_1.month, "Trece")
        self.assertEqual(trece_1.day, 1)

        trece_28 = solar.solar_date_from_parts(2026, 364)
        self.assertEqual(trece_28.month, "Trece")
        self.assertEqual(trece_28.day, 28)

    def test_year_covers_all_months_including_trece_remainder(self) -> None:
        seen = []
        for doy in range(1, 366):
            converted = solar.solar_date_from_parts(2026, doy)
            seen.append(converted.month)
        self.assertEqual(seen[0], "Primary")
        self.assertEqual(seen[-1], "Trece")
        self.assertEqual(len(set(seen)), 13)
        self.assertEqual(seen.count("Trece"), 29)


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
        self.assertIn("Tuesday, Nonary 10, 2026", text)
        self.assertIn("Day 234 / 365", text)
        self.assertIn("Year Progress:", text)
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
        self.assertIn("Trece 29 [Annualis]", text)
        self.assertIn("Annualis", text)

    def test_render_grid_nonary_sunday_start_header(self) -> None:
        text = solar.render_grid("Nonary", 2026, today=date(2026, 8, 11))
        self.assertIn("Nonary 2026", text)
        self.assertIn("Su", text)
        self.assertIn("[10]", text)
        self.assertIn("Today:", text)
        self.assertIn("Tuesday, Nonary 10, 2026", text)

    def test_render_grid_trece_labels(self) -> None:
        text = solar.render_grid("Trece", 2026)
        self.assertIn("A29", text)
        self.assertNotIn("L30", text)
        self.assertIn("Trece 29 = Annualis (A29).", text)

        leap_text = solar.render_grid("Trece", 2024)
        self.assertIn("A29", leap_text)
        self.assertIn("L30", leap_text)
        self.assertIn("Leap Day", leap_text)


class CliTests(unittest.TestCase):
    def test_convert_flag(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main(["--convert", "2026-08-11"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Tuesday, Nonary 10, 2026", output)
        self.assertIn("Day 234 / 365", output)

    def test_grid_flag(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = solar.main(["--grid", "Primary"])
        self.assertEqual(code, 0)
        output = buffer.getvalue()
        self.assertIn("Primary", output)
        self.assertIn("Su", output)
        self.assertRegex(output, r"\b28\b")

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
        self.assertIn("Year Progress:", output)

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
