"""
Unit tests for RecurrenceRule model.

Tests the recurrence rule validation including frequency, interval,
days_of_week, monthly_mode coherence, and date boundaries.
"""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from app.models.event import (
    MonthlyMode,
    RecurrenceFrequency,
    RecurrenceRule,
)


class TestRecurrenceRuleBasicValidation:
    """Tests for basic RecurrenceRule field validation."""

    def test_valid_daily_recurrence(self) -> None:
        """Test creating a valid daily recurrence rule."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.frequency == RecurrenceFrequency.DAILY
        assert rule.interval == 1

    def test_valid_weekly_recurrence_with_days(self) -> None:
        """Test creating a valid weekly recurrence with specific days."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            days_of_week=[0, 2, 4],  # Monday, Wednesday, Friday
        )
        assert rule.frequency == RecurrenceFrequency.WEEKLY
        assert rule.days_of_week == [0, 2, 4]

    def test_valid_monthly_day_of_month(self) -> None:
        """Test creating a valid monthly recurrence on same day of month."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            monthly_mode=MonthlyMode.DAY_OF_MONTH,
        )
        assert rule.monthly_mode == MonthlyMode.DAY_OF_MONTH

    def test_valid_monthly_weekday_of_month(self) -> None:
        """Test creating a valid monthly recurrence on Nth weekday."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
            weekday_ordinal=2,
            days_of_week=[1],  # 2nd Tuesday of month
        )
        assert rule.monthly_mode == MonthlyMode.WEEKDAY_OF_MONTH
        assert rule.weekday_ordinal == 2
        assert rule.days_of_week == [1]

    def test_valid_yearly_recurrence(self) -> None:
        """Test creating a valid yearly recurrence."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.YEARLY)
        assert rule.frequency == RecurrenceFrequency.YEARLY


class TestRecurrenceRuleIntervalValidation:
    """Tests for interval field validation."""

    def test_interval_default_is_one(self) -> None:
        """Test that interval defaults to 1."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.interval == 1

    def test_interval_minimum_value(self) -> None:
        """Test interval minimum value is 1."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
        )
        assert rule.interval == 1

    def test_interval_maximum_value(self) -> None:
        """Test interval maximum value is 365."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=365,
        )
        assert rule.interval == 365

    def test_interval_below_minimum_raises_error(self) -> None:
        """Test interval below 1 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.DAILY,
                interval=0,
            )
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_interval_above_maximum_raises_error(self) -> None:
        """Test interval above 365 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.DAILY,
                interval=366,
            )
        assert "less than or equal to 365" in str(exc_info.value)


class TestRecurrenceRuleDaysOfWeekValidation:
    """Tests for days_of_week field validation."""

    def test_days_of_week_defaults_empty(self) -> None:
        """Test days_of_week defaults to empty list."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.days_of_week == []

    def test_valid_days_of_week_single_day(self) -> None:
        """Test valid single day of week."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            days_of_week=[0],  # Monday
        )
        assert rule.days_of_week == [0]

    def test_valid_days_of_week_multiple_days(self) -> None:
        """Test valid multiple days of week."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            days_of_week=[0, 2, 4],  # Monday, Wednesday, Friday
        )
        assert rule.days_of_week == [0, 2, 4]

    def test_days_of_week_all_days(self) -> None:
        """Test all days of week are valid."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            days_of_week=[0, 1, 2, 3, 4, 5, 6],
        )
        assert rule.days_of_week == [0, 1, 2, 3, 4, 5, 6]

    def test_days_of_week_sorted_and_deduplicated(self) -> None:
        """Test days_of_week are sorted and deduplicated."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            days_of_week=[4, 0, 2, 0, 4],
        )
        assert rule.days_of_week == [0, 2, 4]

    def test_days_of_week_below_minimum_raises_error(self) -> None:
        """Test day below 0 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.WEEKLY,
                days_of_week=[-1],
            )
        assert "0-6" in str(exc_info.value)

    def test_days_of_week_above_maximum_raises_error(self) -> None:
        """Test day above 6 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.WEEKLY,
                days_of_week=[7],
            )
        assert "0-6" in str(exc_info.value)


class TestRecurrenceRuleWeekdayOrdinalValidation:
    """Tests for weekday_ordinal field validation."""

    def test_weekday_ordinal_defaults_none(self) -> None:
        """Test weekday_ordinal defaults to None."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.weekday_ordinal is None

    def test_valid_weekday_ordinal_minimum(self) -> None:
        """Test weekday_ordinal minimum value is 1."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
            weekday_ordinal=1,
            days_of_week=[0],
        )
        assert rule.weekday_ordinal == 1

    def test_valid_weekday_ordinal_maximum(self) -> None:
        """Test weekday_ordinal maximum value is 5."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
            weekday_ordinal=5,
            days_of_week=[0],
        )
        assert rule.weekday_ordinal == 5

    def test_weekday_ordinal_below_minimum_raises_error(self) -> None:
        """Test weekday_ordinal below 1 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.MONTHLY,
                monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
                weekday_ordinal=0,
                days_of_week=[0],
            )
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_weekday_ordinal_above_maximum_raises_error(self) -> None:
        """Test weekday_ordinal above 5 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.MONTHLY,
                monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
                weekday_ordinal=6,
                days_of_week=[0],
            )
        assert "less than or equal to 5" in str(exc_info.value)


class TestRecurrenceRuleCoherenceValidation:
    """Tests for field coherence validation."""

    def test_weekday_of_month_requires_weekday_ordinal(self) -> None:
        """Test WEEKDAY_OF_MONTH mode requires weekday_ordinal."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.MONTHLY,
                monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
                days_of_week=[1],
            )
        assert "weekday_ordinal is required" in str(exc_info.value)

    def test_weekday_of_month_requires_single_day(self) -> None:
        """Test WEEKDAY_OF_MONTH mode requires exactly one day."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.MONTHLY,
                monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
                weekday_ordinal=2,
                days_of_week=[0, 1],  # Multiple days - invalid
            )
        assert "exactly one day" in str(exc_info.value)

    def test_weekday_of_month_requires_at_least_one_day(self) -> None:
        """Test WEEKDAY_OF_MONTH mode requires at least one day."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.MONTHLY,
                monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
                weekday_ordinal=2,
                days_of_week=[],  # No days - invalid
            )
        assert "exactly one day" in str(exc_info.value)

    def test_day_of_month_allows_empty_days_of_week(self) -> None:
        """Test DAY_OF_MONTH mode allows empty days_of_week."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            monthly_mode=MonthlyMode.DAY_OF_MONTH,
        )
        assert rule.days_of_week == []


class TestRecurrenceRuleEndConditions:
    """Tests for end conditions (end_date, max_occurrences)."""

    def test_end_date_defaults_none(self) -> None:
        """Test end_date defaults to None."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.end_date is None

    def test_max_occurrences_defaults_none(self) -> None:
        """Test max_occurrences defaults to None."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.max_occurrences is None

    def test_valid_end_date(self) -> None:
        """Test setting a valid end_date."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            end_date=date(2025, 12, 31),
        )
        assert rule.end_date == date(2025, 12, 31)

    def test_valid_max_occurrences(self) -> None:
        """Test setting valid max_occurrences."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            max_occurrences=10,
        )
        assert rule.max_occurrences == 10

    def test_max_occurrences_minimum_is_one(self) -> None:
        """Test max_occurrences minimum is 1."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            max_occurrences=1,
        )
        assert rule.max_occurrences == 1

    def test_max_occurrences_below_minimum_raises_error(self) -> None:
        """Test max_occurrences below 1 raises error."""
        with pytest.raises(ValidationError) as exc_info:
            RecurrenceRule(
                frequency=RecurrenceFrequency.WEEKLY,
                max_occurrences=0,
            )
        assert "greater than or equal to 1" in str(exc_info.value)

    def test_both_end_conditions_allowed(self) -> None:
        """Test both end_date and max_occurrences can be set."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            end_date=date(2025, 12, 31),
            max_occurrences=52,
        )
        assert rule.end_date == date(2025, 12, 31)
        assert rule.max_occurrences == 52


class TestRecurrenceRuleExcludedDates:
    """Tests for excluded_dates field."""

    def test_excluded_dates_defaults_empty(self) -> None:
        """Test excluded_dates defaults to empty list."""
        rule = RecurrenceRule(frequency=RecurrenceFrequency.DAILY)
        assert rule.excluded_dates == []

    def test_valid_excluded_dates(self) -> None:
        """Test setting valid excluded_dates."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            excluded_dates=[
                date(2025, 6, 15),
                date(2025, 7, 4),
            ],
        )
        assert len(rule.excluded_dates) == 2
        assert date(2025, 6, 15) in rule.excluded_dates
        assert date(2025, 7, 4) in rule.excluded_dates


class TestRecurrenceRuleCompleteExamples:
    """Tests for complete recurrence rule examples from CDC."""

    def test_every_day(self) -> None:
        """Test: Tous les jours."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=1,
        )
        assert rule.frequency == RecurrenceFrequency.DAILY
        assert rule.interval == 1

    def test_every_other_day(self) -> None:
        """Test: Un jour sur deux."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.DAILY,
            interval=2,
        )
        assert rule.interval == 2

    def test_every_monday(self) -> None:
        """Test: Toutes les semaines le lundi."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            days_of_week=[0],
        )
        assert rule.days_of_week == [0]

    def test_every_3_weeks_mon_thu(self) -> None:
        """Test: Toutes les 3 semaines lu+je."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=3,
            days_of_week=[0, 3],
        )
        assert rule.interval == 3
        assert rule.days_of_week == [0, 3]

    def test_monthly_15th(self) -> None:
        """Test: Tous les mois le 15."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            interval=1,
            monthly_mode=MonthlyMode.DAY_OF_MONTH,
        )
        assert rule.monthly_mode == MonthlyMode.DAY_OF_MONTH

    def test_every_2_months_2nd_tuesday(self) -> None:
        """Test: Tous les 2 mois le 2ème mardi."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.MONTHLY,
            interval=2,
            monthly_mode=MonthlyMode.WEEKDAY_OF_MONTH,
            days_of_week=[1],
            weekday_ordinal=2,
        )
        assert rule.interval == 2
        assert rule.monthly_mode == MonthlyMode.WEEKDAY_OF_MONTH
        assert rule.weekday_ordinal == 2
        assert rule.days_of_week == [1]

    def test_yearly_anniversary(self) -> None:
        """Test: Tous les ans (anniversaire)."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.YEARLY,
            interval=1,
        )
        assert rule.frequency == RecurrenceFrequency.YEARLY

    def test_weekly_10_times(self) -> None:
        """Test: Toutes les semaines x 10."""
        rule = RecurrenceRule(
            frequency=RecurrenceFrequency.WEEKLY,
            interval=1,
            max_occurrences=10,
        )
        assert rule.max_occurrences == 10
