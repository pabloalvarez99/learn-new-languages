"""Streak tracking system."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Optional
import sqlite3


@dataclass
class StreakInfo:
    """Information about user's streaks."""
    current: int
    longest: int
    today_completed: int
    today_time_minutes: int
    is_active_today: bool


class StreakManager:
    """Manage daily practice streaks."""

    def __init__(self, db_connection_factory):
        """
        Initialize with a function that returns a database connection.

        Args:
            db_connection_factory: Callable that returns sqlite3.Connection
        """
        self._connect = db_connection_factory

    def record_activity(self, exercises_completed: int = 1, time_minutes: int = 0):
        """Record activity for today."""
        today = date.today().isoformat()

        with self._connect() as conn:
            conn.execute("""
                INSERT INTO streaks (date, exercises_completed, time_spent_minutes)
                VALUES (?, ?, ?)
                ON CONFLICT(date) DO UPDATE SET
                    exercises_completed = exercises_completed + ?,
                    time_spent_minutes = time_spent_minutes + ?
            """, (today, exercises_completed, time_minutes,
                  exercises_completed, time_minutes))
            conn.commit()

    def get_streak_info(self) -> StreakInfo:
        """Get comprehensive streak information."""
        current = self._get_current_streak()
        longest = self._get_longest_streak()
        today_stats = self._get_today_stats()

        return StreakInfo(
            current=current,
            longest=longest,
            today_completed=today_stats[0],
            today_time_minutes=today_stats[1],
            is_active_today=today_stats[0] > 0,
        )

    def _get_current_streak(self) -> int:
        """Calculate current consecutive day streak."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT date FROM streaks WHERE exercises_completed > 0 ORDER BY date DESC LIMIT 60"
            )
            rows = cursor.fetchall()

        if not rows:
            return 0

        streak = 0
        expected = date.today()

        for (d,) in rows:
            row_date = date.fromisoformat(d)
            if row_date == expected:
                streak += 1
                expected -= timedelta(days=1)
            elif row_date < expected:
                # Allow one day gap if today hasn't been recorded yet
                if streak == 0 and row_date == expected - timedelta(days=1):
                    streak += 1
                    expected = row_date - timedelta(days=1)
                else:
                    break

        return streak

    def _get_longest_streak(self) -> int:
        """Calculate longest ever streak."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT date FROM streaks WHERE exercises_completed > 0 ORDER BY date"
            )
            rows = cursor.fetchall()

        if not rows:
            return 0

        longest = 0
        current = 0
        prev_date = None

        for (d,) in rows:
            row_date = date.fromisoformat(d)

            if prev_date is None:
                current = 1
            elif row_date == prev_date + timedelta(days=1):
                current += 1
            else:
                longest = max(longest, current)
                current = 1

            prev_date = row_date

        return max(longest, current)

    def _get_today_stats(self) -> tuple[int, int]:
        """Get today's exercise count and time."""
        today = date.today().isoformat()

        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT exercises_completed, time_spent_minutes FROM streaks WHERE date = ?",
                (today,)
            )
            row = cursor.fetchone()

        if row:
            return row[0], row[1]
        return 0, 0

    def get_weekly_activity(self) -> List[tuple[str, int]]:
        """Get activity for the last 7 days."""
        result = []
        today = date.today()

        with self._connect() as conn:
            for i in range(6, -1, -1):
                d = today - timedelta(days=i)
                cursor = conn.execute(
                    "SELECT exercises_completed FROM streaks WHERE date = ?",
                    (d.isoformat(),)
                )
                row = cursor.fetchone()
                count = row[0] if row else 0
                day_name = d.strftime("%a")
                result.append((day_name, count))

        return result

    def check_streak_at_risk(self) -> bool:
        """Check if streak is at risk (no activity today and had streak yesterday)."""
        today = date.today()
        yesterday = today - timedelta(days=1)

        with self._connect() as conn:
            # Check today
            cursor = conn.execute(
                "SELECT exercises_completed FROM streaks WHERE date = ?",
                (today.isoformat(),)
            )
            today_row = cursor.fetchone()
            today_active = today_row and today_row[0] > 0

            if today_active:
                return False

            # Check yesterday
            cursor = conn.execute(
                "SELECT exercises_completed FROM streaks WHERE date = ?",
                (yesterday.isoformat(),)
            )
            yesterday_row = cursor.fetchone()
            yesterday_active = yesterday_row and yesterday_row[0] > 0

            return yesterday_active
