"""Database models (dataclasses for SQLite rows)."""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional

from ..core.exercise import ExerciseStatus


@dataclass
class Progress:
    """User progress for an exercise."""

    exercise_id: str
    status: ExerciseStatus = ExerciseStatus.PENDING
    attempts: int = 0
    first_attempt_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    time_spent_seconds: int = 0
    hints_used: int = 0
    points_earned: int = 0

    def to_row(self) -> tuple:
        """Convert to database row tuple."""
        return (
            self.exercise_id,
            self.status.value,
            self.attempts,
            self.first_attempt_at.isoformat() if self.first_attempt_at else None,
            self.completed_at.isoformat() if self.completed_at else None,
            self.time_spent_seconds,
            self.hints_used,
            self.points_earned,
        )

    @classmethod
    def from_row(cls, row: tuple) -> "Progress":
        """Create from database row."""
        return cls(
            exercise_id=row[0],
            status=ExerciseStatus(row[1]),
            attempts=row[2],
            first_attempt_at=datetime.fromisoformat(row[3]) if row[3] else None,
            completed_at=datetime.fromisoformat(row[4]) if row[4] else None,
            time_spent_seconds=row[5],
            hints_used=row[6],
            points_earned=row[7],
        )


@dataclass
class Streak:
    """Daily practice streak."""

    date: date
    exercises_completed: int = 0
    time_spent_minutes: int = 0

    def to_row(self) -> tuple:
        """Convert to database row tuple."""
        return (
            self.date.isoformat(),
            self.exercises_completed,
            self.time_spent_minutes,
        )

    @classmethod
    def from_row(cls, row: tuple) -> "Streak":
        """Create from database row."""
        return cls(
            date=date.fromisoformat(row[0]),
            exercises_completed=row[1],
            time_spent_minutes=row[2],
        )


@dataclass
class Stats:
    """Aggregated statistics."""

    total_exercises: int = 0
    completed_exercises: int = 0
    total_points: int = 0
    current_streak: int = 0
    longest_streak: int = 0
    total_time_minutes: int = 0

    @property
    def completion_percentage(self) -> float:
        """Overall completion percentage."""
        if self.total_exercises == 0:
            return 0.0
        return (self.completed_exercises / self.total_exercises) * 100
