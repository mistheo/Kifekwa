"""
Unit tests for RecurrenceService.

Tests the recurrence engine for calculating event occurrences
based on various RecurrenceRule configurations.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from app.models.event import MonthlyMode, RecurrenceFrequency, RecurrenceRule
from app.services.recurrence_service import RecurrenceService


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def daily_rule() -> RecurrenceRule:
    """Create a daily recurrence rule."""
    return RecurrenceRule(
        frequency=RecurrenceFrequency.DAILY,
        interval=1,
    )


@pytest.fixture
def weekly_rule() -> RecurrenceRule:
    """Create a weekly recurrence rule (every Monday)."""
    return RecurrenceRule(
        frequency=RecurrenceFrequency.WEEKLY,
        interval=1,
        days_of_week=[0],  # Monday
    )


@pytest.fixture
def monthly_day_rule() -> RecurrenceRule:
    """Create a monthly recurrence rule (same day of month)."""
    return RecurrenceRule(
        frequency=RecurrenceFrequency.MONTHLY,
        interval=1,
        monthly_mode=MonthlyMode.DAY_OF_MONTH,
    )


@pytest.fixture
def yearly_rule() -> RecurrenceRule:
    """Create a yearly recurrence rule."""
    return RecurrenceRule(
        frequency=RecurrenceFrequency.YEARLY,
        interval=1,
    )


# =============================================================================
# DAILY RECURRENCE TESTS
# =============================================================================


class TestDailyRecurrence:
    """Tests for daily recurrence pattern."""

    def test_daily_every_day(self, daily_rule: RecurrenceRule) -> None:
        """Test daily recurrence generates consecutive days."""
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 7, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=daily_rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 7
        assert occurrences[0] == date(2026, 3, 1)
        assert occurrences[-1] == date(2026, 3, 7)

    def test_daily_every_other_day(self) -> None:
        """Test daily recurrence with interval=2 (every other day)."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=2,
        )
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 10, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 5
        assert occurrences == [
            date(2026, 3, 1),
            date(2026, 3, 3),
            date(2026, 3, 5),
            date(2026, 3, 7),
            date(2026, 3, 9),
        ]

    def test_daily_with_max_occurrences(self) -> None:
        """Test daily recurrence respects max_occurrences."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
            max_occurrences=3,
        )
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 3
        assert occurrences == [
            date(2026, 3, 1),
            date(2026, 3, 2),
            date(2026, 3, 3),
        ]

    def test_daily_with_end_date(self) -> None:
        """Test daily recurrence respects end_date."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
            end_date=date(2026, 3, 5),
        )
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 5
        assert occurrences[-1] == date(2026, 3, 5)

    def test_daily_with_excluded_dates(self) -> None:
        """Test daily recurrence skips excluded dates."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
            excluded_dates=[date(2026, 3, 3), date(2026, 3, 5)],
        )
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 7, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 5
        assert date(2026, 3, 3) not in occurrences
        assert date(2026, 3, 5) not in occurrences


# =============================================================================
# WEEKLY RECURRENCE TESTS
# =============================================================================


class TestWeeklyRecurrence:
    """Tests for weekly recurrence pattern."""

    def test_weekly_single_day(self, weekly_rule: RecurrenceRule) -> None:
        """Test weekly recurrence on a single day (Monday)."""
        # March 2, 2026 is a Monday
        event_start = datetime(2026, 3, 2, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=weekly_rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # March 2026: Mondays are 2, 9, 16, 23, 30
        assert len(occurrences) == 5
        assert all(d.weekday() == 0 for d in occurrences)  # All Mondays

    def test_weekly_multiple_days(self) -> None:
        """Test weekly recurrence on multiple days (Mon, Wed, Fri)."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            days_of_week=[0, 2, 4],  # Mon, Wed, Fri
        )
        # March 2, 2026 is a Monday
        event_start = datetime(2026, 3, 2, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 2, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 8, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # First week: Mon 2, Wed 4, Fri 6
        assert len(occurrences) == 3
        assert date(2026, 3, 2) in occurrences  # Monday
        assert date(2026, 3, 4) in occurrences  # Wednesday
        assert date(2026, 3, 6) in occurrences  # Friday

    def test_weekly_every_two_weeks(self) -> None:
        """Test bi-weekly recurrence."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=2,
            days_of_week=[0],  # Monday
        )
        # March 2, 2026 is a Monday
        event_start = datetime(2026, 3, 2, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # Every 2 weeks: March 2, 16, 30
        assert len(occurrences) == 3
        assert occurrences == [
            date(2026, 3, 2),
            date(2026, 3, 16),
            date(2026, 3, 30),
        ]

    def test_weekly_no_days_specified_uses_event_day(self) -> None:
        """Test that weekly recurrence uses event day when days_of_week empty."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            days_of_week=[],
        )
        # March 4, 2026 is a Wednesday
        event_start = datetime(2026, 3, 4, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # All Wednesdays in March: 4, 11, 18, 25
        assert all(d.weekday() == 2 for d in occurrences)  # All Wednesdays


# =============================================================================
# MONTHLY RECURRENCE TESTS
# =============================================================================


class TestMonthlyRecurrence:
    """Tests for monthly recurrence pattern."""

    def test_monthly_same_day_of_month(self, monthly_day_rule: RecurrenceRule) -> None:
        """Test monthly recurrence on same day of month."""
        event_start = datetime(2026, 1, 15, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 6, 30, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=monthly_day_rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # Jan-Jun: 15th of each month
        assert len(occurrences) == 6
        assert all(d.day == 15 for d in occurrences)

    def test_monthly_handles_short_months(self) -> None:
        """Test monthly recurrence handles months with fewer days."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            interval=1,
            monthly_mode=MonthlyMode.DAY_OF_MONTH,
        )
        # Start on the 31st
        event_start = datetime(2026, 1, 31, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 4, 30, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # Jan 31, Feb 28, Mar 31, Apr 30
        assert len(occurrences) == 4
        assert date(2026, 1, 31) in occurrences
        assert date(2026, 2, 28) in occurrences  # Feb has 28 days
        assert date(2026, 3, 31) in occurrences
        assert date(2026, 4, 30) in occurrences  # Apr has 30 days

    def test_monthly_nth_weekday(self) -> None:
        """Test monthly recurrence on Nth weekday of month."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            interval=1,
            monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
            days_of_week=[1],  # Tuesday
            weekday_ordinal=2,  # 2nd Tuesday
        )
        event_start = datetime(2026, 1, 13, 10, 0, tzinfo=UTC)  # 2nd Tuesday Jan 2026
        range_start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 3
        # Verify all are 2nd Tuesdays
        assert occurrences[0] == date(2026, 1, 13)  # 2nd Tuesday Jan
        assert occurrences[1] == date(2026, 2, 10)  # 2nd Tuesday Feb
        assert occurrences[2] == date(2026, 3, 10)  # 2nd Tuesday Mar

    def test_monthly_every_two_months(self) -> None:
        """Test bi-monthly recurrence."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            interval=2,
            monthly_mode=MonthlyMode.DAY_OF_MONTH,
        )
        event_start = datetime(2026, 1, 15, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 12, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # Every 2 months: Jan, Mar, May, Jul, Sep, Nov
        assert len(occurrences) == 6
        expected_months = [1, 3, 5, 7, 9, 11]
        assert [d.month for d in occurrences] == expected_months


# =============================================================================
# YEARLY RECURRENCE TESTS
# =============================================================================


class TestYearlyRecurrence:
    """Tests for yearly recurrence pattern."""

    def test_yearly_same_date(self, yearly_rule: RecurrenceRule) -> None:
        """Test yearly recurrence on same date each year."""
        event_start = datetime(2026, 3, 15, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2030, 12, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=yearly_rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 5
        assert all(d.month == 3 and d.day == 15 for d in occurrences)
        assert [d.year for d in occurrences] == [2026, 2027, 2028, 2029, 2030]

    def test_yearly_handles_leap_year(self) -> None:
        """Test yearly recurrence handles Feb 29 in non-leap years."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.YEARLY,
            interval=1,
        )
        # 2028 is a leap year
        event_start = datetime(2028, 2, 29, 10, 0, tzinfo=UTC)
        range_start = datetime(2028, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2032, 12, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # 2028, 2029, 2030, 2031, 2032
        assert len(occurrences) == 5
        # 2028, 2032 are leap years -> Feb 29
        # 2029, 2030, 2031 are not -> Feb 28
        assert occurrences[0] == date(2028, 2, 29)
        assert occurrences[1] == date(2029, 2, 28)
        assert occurrences[2] == date(2030, 2, 28)
        assert occurrences[3] == date(2031, 2, 28)
        assert occurrences[4] == date(2032, 2, 29)

    def test_yearly_every_two_years(self) -> None:
        """Test recurrence every 2 years."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.YEARLY,
            interval=2,
        )
        event_start = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2035, 12, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # 2026, 2028, 2030, 2032, 2034
        assert len(occurrences) == 5
        assert [d.year for d in occurrences] == [2026, 2028, 2030, 2032, 2034]


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_rule_returns_empty(self) -> None:
        """Test that None rule returns empty list."""
        occurrences = RecurrenceService.compute_occurrences(
            rule=None,  # type: ignore
            event_start=datetime(2026, 3, 1, tzinfo=UTC),
            range_start=datetime(2026, 3, 1, tzinfo=UTC),
            range_end=datetime(2026, 3, 31, tzinfo=UTC),
        )
        assert occurrences == []

    def test_range_before_event_start(self, daily_rule: RecurrenceRule) -> None:
        """Test range that ends before event start returns empty."""
        event_start = datetime(2026, 3, 15, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 10, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=daily_rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 0

    def test_range_after_end_date(self) -> None:
        """Test range that starts after recurrence end_date returns empty."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
            end_date=date(2026, 3, 10),
        )
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 15, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 31, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 0

    def test_all_dates_excluded(self) -> None:
        """Test all dates in range are excluded."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
            excluded_dates=[
                date(2026, 3, 1),
                date(2026, 3, 2),
                date(2026, 3, 3),
            ],
        )
        event_start = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 3, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        assert len(occurrences) == 0

    def test_partial_range_overlap(self, daily_rule: RecurrenceRule) -> None:
        """Test when event starts mid-range."""
        event_start = datetime(2026, 3, 5, 10, 0, tzinfo=UTC)
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 10, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=daily_rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # Only dates from March 5-10
        assert len(occurrences) == 6
        assert occurrences[0] == date(2026, 3, 5)
        assert occurrences[-1] == date(2026, 3, 10)

    def test_results_are_sorted(self) -> None:
        """Test that results are always sorted chronologically."""
        # Use weekly with multiple days to ensure sorting
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            days_of_week=[4, 0, 2],  # Fri, Mon, Wed (unsorted)
        )
        event_start = datetime(2026, 3, 2, 10, 0, tzinfo=UTC)  # Monday
        range_start = datetime(2026, 3, 1, 0, 0, tzinfo=UTC)
        range_end = datetime(2026, 3, 15, 23, 59, tzinfo=UTC)

        occurrences = RecurrenceService.compute_occurrences(
            rule=rule,
            event_start=event_start,
            range_start=range_start,
            range_end=range_end,
        )

        # Verify sorted
        assert occurrences == sorted(occurrences)


# =============================================================================
# HELPER FUNCTION TESTS
# =============================================================================


class TestHelperFunctions:
    """Tests for internal helper functions."""

    def test_nth_weekday_first_monday(self) -> None:
        """Test finding 1st Monday of a month."""
        result = RecurrenceService._get_nth_weekday_of_month(
            year=2026,
            month=3,
            weekday=0,  # Monday
            ordinal=1,
        )
        assert result == date(2026, 3, 2)  # First Monday of March 2026

    def test_nth_weekday_second_friday(self) -> None:
        """Test finding 2nd Friday of a month."""
        result = RecurrenceService._get_nth_weekday_of_month(
            year=2026,
            month=3,
            weekday=4,  # Friday
            ordinal=2,
        )
        assert result == date(2026, 3, 13)  # Second Friday of March 2026

    def test_nth_weekday_fifth_monday_returns_none(self) -> None:
        """Test that 5th weekday returns None when it doesn't exist."""
        # February 2026 only has 4 Mondays (2, 9, 16, 23)
        result = RecurrenceService._get_nth_weekday_of_month(
            year=2026,
            month=2,  # February
            weekday=0,  # Monday
            ordinal=5,
        )
        # February 2026 only has 4 Mondays
        assert result is None

    def test_nth_weekday_last_day_of_month(self) -> None:
        """Test finding 5th weekday when it exists in the month."""
        # March 2026: Mondays are 2, 9, 16, 23, 30
        result = RecurrenceService._get_nth_weekday_of_month(
            year=2026,
            month=3,
            weekday=0,  # Monday
            ordinal=5,
        )
        assert result == date(2026, 3, 30)  # 5th Monday exists (March 30)
