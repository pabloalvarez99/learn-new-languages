"""SQLite database wrapper."""

import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict

from ..core.exercise import Exercise, ExerciseStatus, Language
from .models import Progress, Streak, Stats


class Database:
    """SQLite database for tracking progress and stats."""

    SCHEMA = """
    CREATE TABLE IF NOT EXISTS exercises (
        id TEXT PRIMARY KEY,
        language TEXT NOT NULL,
        module_id TEXT NOT NULL,
        file_name TEXT NOT NULL,
        function_name TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        description TEXT,
        line_number INTEGER DEFAULT 0,
        points INTEGER DEFAULT 10
    );

    CREATE TABLE IF NOT EXISTS progress (
        exercise_id TEXT PRIMARY KEY,
        status TEXT DEFAULT 'pending',
        attempts INTEGER DEFAULT 0,
        first_attempt_at TEXT,
        completed_at TEXT,
        time_spent_seconds INTEGER DEFAULT 0,
        hints_used INTEGER DEFAULT 0,
        points_earned INTEGER DEFAULT 0,
        FOREIGN KEY (exercise_id) REFERENCES exercises(id)
    );

    CREATE TABLE IF NOT EXISTS streaks (
        date TEXT PRIMARY KEY,
        exercises_completed INTEGER DEFAULT 0,
        time_spent_minutes INTEGER DEFAULT 0
    );

    CREATE INDEX IF NOT EXISTS idx_progress_status ON progress(status);
    CREATE INDEX IF NOT EXISTS idx_exercises_language ON exercises(language);
    CREATE INDEX IF NOT EXISTS idx_exercises_module ON exercises(module_id);
    """

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with self._connect() as conn:
            conn.executescript(self.SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        """Create database connection."""
        return sqlite3.connect(self.db_path)

    # ==================== Exercises ====================

    def sync_exercises(self, exercises: List[Exercise]):
        """Sync exercises from scanner to database."""
        with self._connect() as conn:
            cursor = conn.cursor()

            for ex in exercises:
                cursor.execute("""
                    INSERT OR REPLACE INTO exercises
                    (id, language, module_id, file_name, function_name, difficulty, description, line_number, points)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ex.id,
                    ex.language.value,
                    ex.module_id,
                    ex.file_name,
                    ex.function_name,
                    ex.difficulty.value,
                    ex.description,
                    ex.line_number,
                    ex.points,
                ))

                # Initialize progress if not exists
                cursor.execute("""
                    INSERT OR IGNORE INTO progress (exercise_id)
                    VALUES (?)
                """, (ex.id,))

            conn.commit()

    def get_exercise_count(self, language: Optional[Language] = None) -> int:
        """Get total number of exercises."""
        with self._connect() as conn:
            if language:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM exercises WHERE language = ?",
                    (language.value,)
                )
            else:
                cursor = conn.execute("SELECT COUNT(*) FROM exercises")
            return cursor.fetchone()[0]

    # ==================== Progress ====================

    def get_progress(self, exercise_id: str) -> Optional[Progress]:
        """Get progress for an exercise."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT * FROM progress WHERE exercise_id = ?",
                (exercise_id,)
            )
            row = cursor.fetchone()
            return Progress.from_row(row) if row else None

    def update_progress(self, progress: Progress):
        """Update progress for an exercise."""
        with self._connect() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO progress
                (exercise_id, status, attempts, first_attempt_at, completed_at,
                 time_spent_seconds, hints_used, points_earned)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, progress.to_row())
            conn.commit()

    def mark_attempted(self, exercise_id: str):
        """Mark an exercise as attempted."""
        with self._connect() as conn:
            now = datetime.now().isoformat()
            conn.execute("""
                UPDATE progress
                SET status = 'attempted',
                    attempts = attempts + 1,
                    first_attempt_at = COALESCE(first_attempt_at, ?)
                WHERE exercise_id = ?
            """, (now, exercise_id))
            conn.commit()

    def mark_completed(self, exercise_id: str, points: int):
        """Mark an exercise as completed."""
        with self._connect() as conn:
            now = datetime.now().isoformat()
            conn.execute("""
                UPDATE progress
                SET status = 'completed',
                    completed_at = ?,
                    points_earned = ?
                WHERE exercise_id = ?
            """, (now, points, exercise_id))
            conn.commit()

        # Update streak
        self._update_streak()

    def get_completed_count(self, language: Optional[Language] = None) -> int:
        """Get number of completed exercises."""
        with self._connect() as conn:
            if language:
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM progress p
                    JOIN exercises e ON p.exercise_id = e.id
                    WHERE p.status = 'completed' AND e.language = ?
                """, (language.value,))
            else:
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM progress WHERE status = 'completed'"
                )
            return cursor.fetchone()[0]

    def get_progress_by_module(
        self,
        language: Language
    ) -> Dict[str, Dict[str, int]]:
        """Get progress grouped by module."""
        with self._connect() as conn:
            cursor = conn.execute("""
                SELECT e.module_id,
                       COUNT(*) as total,
                       SUM(CASE WHEN p.status = 'completed' THEN 1 ELSE 0 END) as completed
                FROM exercises e
                LEFT JOIN progress p ON e.id = p.exercise_id
                WHERE e.language = ?
                GROUP BY e.module_id
                ORDER BY e.module_id
            """, (language.value,))

            result = {}
            for row in cursor.fetchall():
                result[row[0]] = {"total": row[1], "completed": row[2]}
            return result

    # ==================== Streaks ====================

    def _update_streak(self):
        """Update today's streak entry."""
        today = date.today().isoformat()
        with self._connect() as conn:
            conn.execute("""
                INSERT INTO streaks (date, exercises_completed, time_spent_minutes)
                VALUES (?, 1, 0)
                ON CONFLICT(date) DO UPDATE SET
                    exercises_completed = exercises_completed + 1
            """, (today,))
            conn.commit()

    def get_current_streak(self) -> int:
        """Get current consecutive days streak."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT date FROM streaks ORDER BY date DESC LIMIT 30"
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
                break

        return streak

    def get_total_points(self) -> int:
        """Get total points earned."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT COALESCE(SUM(points_earned), 0) FROM progress"
            )
            return cursor.fetchone()[0]

    # ==================== Stats ====================

    def get_stats(self) -> Stats:
        """Get aggregated statistics."""
        return Stats(
            total_exercises=self.get_exercise_count(),
            completed_exercises=self.get_completed_count(),
            total_points=self.get_total_points(),
            current_streak=self.get_current_streak(),
            total_time_minutes=self._get_total_time(),
        )

    def _get_total_time(self) -> int:
        """Get total time spent in minutes."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT COALESCE(SUM(time_spent_seconds), 0) FROM progress"
            )
            seconds = cursor.fetchone()[0]
            return seconds // 60

    # ==================== Gamification Stats ====================

    def get_completed_modules_count(self, language: Language) -> int:
        """Get number of fully completed modules for a language."""
        progress = self.get_progress_by_module(language)
        return sum(
            1 for data in progress.values()
            if data["completed"] == data["total"] and data["total"] > 0
        )

    def get_perfect_exercises_count(self) -> int:
        """Get count of exercises completed on first try without hints."""
        with self._connect() as conn:
            cursor = conn.execute("""
                SELECT COUNT(*) FROM progress
                WHERE status = 'completed' AND attempts = 1 AND hints_used = 0
            """)
            return cursor.fetchone()[0]

    def get_fastest_completion(self) -> int:
        """Get fastest exercise completion time in seconds."""
        with self._connect() as conn:
            cursor = conn.execute("""
                SELECT MIN(time_spent_seconds) FROM progress
                WHERE status = 'completed' AND time_spent_seconds > 0
            """)
            result = cursor.fetchone()[0]
            return result if result else 0

    def get_connection_factory(self):
        """Return the connection factory for use by other modules."""
        return self._connect
