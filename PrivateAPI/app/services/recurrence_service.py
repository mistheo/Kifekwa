"""
Recurrence service for Kifekwa application.

This module provides the recurrence engine for calculating event occurrences
based on RecurrenceRule configuration. Supports daily, weekly, monthly,
and yearly patterns with intervals, exclusions, and limits.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.event import RecurrenceRule

from app.models.event import MonthlyMode, RecurrenceFrequency

# Constants for date handling
FEBRUARY = 2
LEAP_DAY = 29
FEB_LAST_DAY_NON_LEAP = 28


class RecurrenceService:
    """
    Service for computing event recurrence occurrences.

    Provides methods for calculating all dates when a recurring event
    should occur within a given date range, respecting all recurrence
    rule parameters including intervals, specific days, limits, and exclusions.
    """

    # Maximum occurrences to generate in a single query (safety limit)
    MAX_OCCURRENCES_LIMIT = 1000

    @staticmethod
    def compute_occurrences(
        rule: RecurrenceRule,
        event_start: datetime,
        range_start: datetime,
        range_end: datetime,
    ) -> list[date]:
        """
        Compute all occurrence dates within a date range.

        Parameters
        ----------
        rule : RecurrenceRule
            The recurrence rule configuration.
        event_start : datetime
            The original start datetime of the event.
        range_start : datetime
            Start of the date range to compute occurrences for.
        range_end : datetime
            End of the date range to compute occurrences for.

        Returns
        -------
        list[date]
            List of dates when the event occurs within the range.
            Sorted chronologically.

        Notes
        -----
        - The original event date is included if it falls within the range
        - Excluded dates from the rule are filtered out
        - max_occurrences is respected (counting from event_start)
        - end_date in the rule is respected
        - Results are capped at MAX_OCCURRENCES_LIMIT for safety
        """
        if rule is None:
            return []

        occurrences: list[date] = []
        event_date = event_start.date()
        range_start_date = range_start.date()
        range_end_date = range_end.date()

        # Calculate effective end date considering rule.end_date
        effective_end = range_end_date
        if rule.end_date is not None and rule.end_date < effective_end:
            effective_end = rule.end_date

        # Get excluded dates as a set for O(1) lookup
        excluded_set = set(rule.excluded_dates)

        # Get max_occurrences limit
        max_occ = rule.max_occurrences or RecurrenceService.MAX_OCCURRENCES_LIMIT

        # Generate based on frequency
        if rule.frequency == RecurrenceFrequency.DAILY:
            occurrences, _ = RecurrenceService._compute_daily(
                event_date=event_date,
                interval=rule.interval,
                range_start=range_start_date,
                range_end=effective_end,
                excluded=excluded_set,
                max_occurrences=max_occ,
            )
        elif rule.frequency == RecurrenceFrequency.WEEKLY:
            occurrences, _ = RecurrenceService._compute_weekly(
                event_date=event_date,
                interval=rule.interval,
                days_of_week=rule.days_of_week,
                range_start=range_start_date,
                range_end=effective_end,
                excluded=excluded_set,
                max_occurrences=max_occ,
            )
        elif rule.frequency == RecurrenceFrequency.MONTHLY:
            occurrences, _ = RecurrenceService._compute_monthly(
                event_date=event_date,
                interval=rule.interval,
                monthly_mode=rule.monthly_mode,
                days_of_week=rule.days_of_week,
                weekday_ordinal=rule.weekday_ordinal,
                range_start=range_start_date,
                range_end=effective_end,
                excluded=excluded_set,
                max_occurrences=max_occ,
            )
        elif rule.frequency == RecurrenceFrequency.YEARLY:
            occurrences, _ = RecurrenceService._compute_yearly(
                event_date=event_date,
                interval=rule.interval,
                range_start=range_start_date,
                range_end=effective_end,
                excluded=excluded_set,
                max_occurrences=max_occ,
            )

        return sorted(occurrences)

    @staticmethod
    def _compute_daily(
        event_date: date,
        interval: int,
        range_start: date,
        range_end: date,
        excluded: set[date],
        max_occurrences: int,
    ) -> tuple[list[date], int]:
        """
        Compute daily recurrence occurrences.

        Parameters
        ----------
        event_date : date
            Original event date.
        interval : int
            Days between occurrences.
        range_start : date
            Start of query range.
        range_end : date
            End of query range.
        excluded : set[date]
            Dates to exclude.
        max_occurrences : int
            Maximum total occurrences from event_date.

        Returns
        -------
        tuple[list[date], int]
            List of occurrence dates and total count from event_date.
        """
        occurrences: list[date] = []
        occurrence_count = 0
        current = event_date

        # Fast forward to range_start if possible
        if current < range_start:
            days_diff = (range_start - current).days
            periods_to_skip = days_diff // interval
            current = current + timedelta(days=periods_to_skip * interval)

            # Count skipped occurrences (for max_occurrences tracking)
            occurrence_count = periods_to_skip

        while current <= range_end and occurrence_count < max_occurrences:
            if current >= range_start and current not in excluded:
                occurrences.append(current)
                if len(occurrences) >= RecurrenceService.MAX_OCCURRENCES_LIMIT:
                    break
            occurrence_count += 1
            current = current + timedelta(days=interval)

        return occurrences, occurrence_count

    @staticmethod
    def _compute_weekly(
        event_date: date,
        interval: int,
        days_of_week: list[int],
        range_start: date,
        range_end: date,
        excluded: set[date],
        max_occurrences: int,
    ) -> tuple[list[date], int]:
        """
        Compute weekly recurrence occurrences.

        Parameters
        ----------
        event_date : date
            Original event date.
        interval : int
            Weeks between recurrence periods.
        days_of_week : list[int]
            Days of week to occur (0=Monday...6=Sunday).
        range_start : date
            Start of query range.
        range_end : date
            End of query range.
        excluded : set[date]
            Dates to exclude.
        max_occurrences : int
            Maximum total occurrences from event_date.

        Returns
        -------
        tuple[list[date], int]
            List of occurrence dates and total count from event_date.
        """
        occurrences: list[date] = []
        occurrence_count = 0

        # If no days_of_week specified, use the event's day
        effective_days = days_of_week if days_of_week else [event_date.weekday()]

        # Find the Monday of the event's week (week start)
        event_week_start = event_date - timedelta(days=event_date.weekday())

        # Calculate current week
        current_week_start = event_week_start

        # Fast forward to range_start if possible
        if event_week_start < range_start:
            weeks_diff = (range_start - event_week_start).days // 7
            periods_to_skip = weeks_diff // interval
            current_week_start = event_week_start + timedelta(
                weeks=periods_to_skip * interval
            )
            # Count occurrences in skipped weeks
            occurrence_count = periods_to_skip * len(effective_days)

        while occurrence_count < max_occurrences:
            for day_idx in sorted(effective_days):
                current_date = current_week_start + timedelta(days=day_idx)

                # Skip dates before the original event
                if current_date < event_date:
                    continue

                if current_date > range_end:
                    break

                if current_date >= range_start and current_date not in excluded:
                    occurrences.append(current_date)
                    if len(occurrences) >= RecurrenceService.MAX_OCCURRENCES_LIMIT:
                        return occurrences, occurrence_count

                occurrence_count += 1
                if occurrence_count >= max_occurrences:
                    break

            # Move to next interval week
            current_week_start = current_week_start + timedelta(weeks=interval)

            if current_week_start > range_end:
                break

        return occurrences, occurrence_count

    @staticmethod
    def _compute_monthly(
        event_date: date,
        interval: int,
        monthly_mode: MonthlyMode,
        days_of_week: list[int],
        weekday_ordinal: int | None,
        range_start: date,
        range_end: date,
        excluded: set[date],
        max_occurrences: int,
    ) -> tuple[list[date], int]:
        """
        Compute monthly recurrence occurrences.

        Supports two modes:
        - DAY_OF_MONTH: Same day each month (e.g., every 15th)
        - WEEKDAY_OF_MONTH: Nth weekday of month (e.g., 2nd Tuesday)

        Parameters
        ----------
        event_date : date
            Original event date.
        interval : int
            Months between occurrences.
        monthly_mode : MonthlyMode
            How to calculate the day within each month.
        days_of_week : list[int]
            Day of week for WEEKDAY_OF_MONTH mode.
        weekday_ordinal : int | None
            Nth occurrence for WEEKDAY_OF_MONTH mode.
        range_start : date
            Start of query range.
        range_end : date
            End of query range.
        excluded : set[date]
            Dates to exclude.
        max_occurrences : int
            Maximum total occurrences from event_date.

        Returns
        -------
        tuple[list[date], int]
            List of occurrence dates and total count from event_date.
        """
        occurrences: list[date] = []
        occurrence_count = 0

        current_year = event_date.year
        current_month = event_date.month

        # Fast forward to range_start if possible
        if event_date < range_start:
            months_diff = (
                (range_start.year - event_date.year) * 12
                + range_start.month
                - event_date.month
            )
            periods_to_skip = months_diff // interval
            total_months = (
                event_date.year * 12 + event_date.month - 1 + periods_to_skip * interval
            )
            current_year = total_months // 12
            current_month = (total_months % 12) + 1
            occurrence_count = periods_to_skip

        while occurrence_count < max_occurrences:
            # Calculate the occurrence date for this month
            occ_date = RecurrenceService._get_monthly_occurrence_date(
                current_year,
                current_month,
                event_date.day,
                monthly_mode,
                days_of_week,
                weekday_ordinal,
            )

            if occ_date is not None:
                if occ_date > range_end:
                    break

                # Skip dates before the original event and excluded dates
                if (
                    occ_date >= range_start
                    and occ_date not in excluded
                    and occ_date >= event_date
                ):
                    occurrences.append(occ_date)
                    if len(occurrences) >= RecurrenceService.MAX_OCCURRENCES_LIMIT:
                        break

            occurrence_count += 1

            # Move to next interval month
            total_months = current_year * 12 + current_month - 1 + interval
            current_year = total_months // 12
            current_month = (total_months % 12) + 1

        return occurrences, occurrence_count

    @staticmethod
    def _get_monthly_occurrence_date(
        year: int,
        month: int,
        original_day: int,
        monthly_mode: MonthlyMode,
        days_of_week: list[int],
        weekday_ordinal: int | None,
    ) -> date | None:
        """
        Get the occurrence date for a specific month.

        Parameters
        ----------
        year : int
            Year of the month.
        month : int
            Month number (1-12).
        original_day : int
            Original event day of month.
        monthly_mode : MonthlyMode
            How to calculate the day.
        days_of_week : list[int]
            Day of week for WEEKDAY_OF_MONTH mode.
        weekday_ordinal : int | None
            Nth occurrence for WEEKDAY_OF_MONTH mode.

        Returns
        -------
        date | None
            The occurrence date, or None if invalid (e.g., Feb 30).
        """
        if monthly_mode == MonthlyMode.DAY_OF_MONTH:
            # Same day of month
            days_in_month = monthrange(year, month)[1]
            day = min(original_day, days_in_month)
            return date(year, month, day)

        # WEEKDAY_OF_MONTH mode
        if not days_of_week or weekday_ordinal is None:
            return None

        target_weekday = days_of_week[0]
        return RecurrenceService._get_nth_weekday_of_month(
            year, month, target_weekday, weekday_ordinal
        )

    @staticmethod
    def _get_nth_weekday_of_month(
        year: int,
        month: int,
        weekday: int,
        ordinal: int,
    ) -> date | None:
        """
        Get the Nth occurrence of a weekday in a month.

        Parameters
        ----------
        year : int
            Year.
        month : int
            Month (1-12).
        weekday : int
            Day of week (0=Monday...6=Sunday).
        ordinal : int
            Nth occurrence (1-5).

        Returns
        -------
        date | None
            The date, or None if it doesn't exist (e.g., 5th Monday).
        """
        # Find first occurrence of the weekday
        first_day = date(year, month, 1)
        first_weekday = first_day.weekday()

        # Days until first occurrence of target weekday
        days_until = (weekday - first_weekday) % 7
        first_occurrence = first_day + timedelta(days=days_until)

        # Calculate Nth occurrence
        target_date = first_occurrence + timedelta(weeks=ordinal - 1)

        # Check if still in the same month
        if target_date.month != month:
            return None

        return target_date

    @staticmethod
    def _compute_yearly(
        event_date: date,
        interval: int,
        range_start: date,
        range_end: date,
        excluded: set[date],
        max_occurrences: int,
    ) -> tuple[list[date], int]:
        """
        Compute yearly recurrence occurrences.

        Parameters
        ----------
        event_date : date
            Original event date.
        interval : int
            Years between occurrences.
        range_start : date
            Start of query range.
        range_end : date
            End of query range.
        excluded : set[date]
            Dates to exclude.
        max_occurrences : int
            Maximum total occurrences from event_date.

        Returns
        -------
        tuple[list[date], int]
            List of occurrence dates and total count from event_date.
        """
        occurrences: list[date] = []
        occurrence_count = 0

        current_year = event_date.year

        # Fast forward to range_start if possible
        if event_date.year < range_start.year:
            years_diff = range_start.year - event_date.year
            periods_to_skip = years_diff // interval
            current_year = event_date.year + periods_to_skip * interval
            occurrence_count = periods_to_skip

        while occurrence_count < max_occurrences:
            # Handle leap year for Feb 29
            try:
                occ_date = date(current_year, event_date.month, event_date.day)
            except ValueError:
                # Feb 29 in non-leap year -> use Feb 28
                if event_date.month == FEBRUARY and event_date.day == LEAP_DAY:
                    occ_date = date(current_year, FEBRUARY, FEB_LAST_DAY_NON_LEAP)
                else:
                    current_year += interval
                    occurrence_count += 1
                    continue

            if occ_date > range_end:
                break

            # Skip dates before the original event and excluded dates
            if (
                occ_date >= range_start
                and occ_date not in excluded
                and occ_date >= event_date
            ):
                occurrences.append(occ_date)
                if len(occurrences) >= RecurrenceService.MAX_OCCURRENCES_LIMIT:
                    break

            occurrence_count += 1
            current_year += interval

        return occurrences, occurrence_count
