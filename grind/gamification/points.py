"""Points calculation system."""

from dataclasses import dataclass
from typing import Optional

from ..core.exercise import Difficulty


@dataclass
class PointsResult:
    """Result of points calculation."""
    base_points: int
    multiplier: float
    bonus: int
    penalty: int
    total: int
    breakdown: str


class PointsCalculator:
    """Calculate points earned for completing exercises."""

    BASE_POINTS = {
        Difficulty.BASICO: 10,
        Difficulty.INTERMEDIO: 20,
        Difficulty.AVANZADO: 30,
        Difficulty.EXTRA: 40,
        Difficulty.INTEGRACION: 50,
    }

    # Multipliers
    FIRST_TRY_MULTIPLIER = 1.5
    FAST_COMPLETION_MULTIPLIER = 1.2  # < 5 minutes
    VERY_FAST_MULTIPLIER = 1.5  # < 2 minutes

    # Penalties
    HINT_PENALTY_PERCENT = 0.15  # 15% per hint used

    # Bonuses
    STREAK_BONUS = {
        3: 5,    # 3+ day streak: +5 points
        7: 10,   # 7+ day streak: +10 points
        14: 20,  # 14+ day streak: +20 points
        30: 50,  # 30+ day streak: +50 points
    }

    def calculate(
        self,
        difficulty: Difficulty,
        attempts: int = 1,
        hints_used: int = 0,
        time_seconds: int = 0,
        current_streak: int = 0,
    ) -> PointsResult:
        """
        Calculate points for completing an exercise.

        Args:
            difficulty: Exercise difficulty level
            attempts: Number of attempts (1 = first try)
            hints_used: Number of hints used
            time_seconds: Time spent on exercise
            current_streak: Current day streak

        Returns:
            PointsResult with breakdown
        """
        base = self.BASE_POINTS.get(difficulty, 10)
        multiplier = 1.0
        bonus = 0
        penalty = 0
        breakdown_parts = [f"Base: {base}"]

        # First try bonus
        if attempts == 1:
            multiplier *= self.FIRST_TRY_MULTIPLIER
            breakdown_parts.append(f"First try: x{self.FIRST_TRY_MULTIPLIER}")

        # Speed bonus
        if time_seconds > 0:
            if time_seconds < 120:  # < 2 minutes
                multiplier *= self.VERY_FAST_MULTIPLIER
                breakdown_parts.append(f"Very fast (<2min): x{self.VERY_FAST_MULTIPLIER}")
            elif time_seconds < 300:  # < 5 minutes
                multiplier *= self.FAST_COMPLETION_MULTIPLIER
                breakdown_parts.append(f"Fast (<5min): x{self.FAST_COMPLETION_MULTIPLIER}")

        # Hint penalty
        if hints_used > 0:
            penalty_pct = hints_used * self.HINT_PENALTY_PERCENT
            penalty = int(base * penalty_pct)
            breakdown_parts.append(f"Hints ({hints_used}): -{penalty}")

        # Streak bonus
        for threshold, bonus_pts in sorted(self.STREAK_BONUS.items(), reverse=True):
            if current_streak >= threshold:
                bonus = bonus_pts
                breakdown_parts.append(f"Streak ({current_streak}d): +{bonus}")
                break

        # Calculate total
        subtotal = int(base * multiplier)
        total = max(1, subtotal - penalty + bonus)  # Minimum 1 point

        breakdown_parts.append(f"Total: {total}")

        return PointsResult(
            base_points=base,
            multiplier=multiplier,
            bonus=bonus,
            penalty=penalty,
            total=total,
            breakdown=" | ".join(breakdown_parts),
        )

    def get_level(self, total_points: int) -> tuple[int, str, int]:
        """
        Get user level based on total points.

        Returns:
            (level, title, points_to_next_level)
        """
        LEVELS = [
            (0, "Novato"),
            (100, "Aprendiz"),
            (300, "Estudiante"),
            (600, "Practicante"),
            (1000, "Competente"),
            (1500, "Avanzado"),
            (2500, "Experto"),
            (4000, "Maestro"),
            (6000, "Gran Maestro"),
            (10000, "Leyenda"),
        ]

        current_level = 0
        current_title = "Novato"
        next_threshold = 100

        for i, (threshold, title) in enumerate(LEVELS):
            if total_points >= threshold:
                current_level = i + 1
                current_title = title
                if i + 1 < len(LEVELS):
                    next_threshold = LEVELS[i + 1][0]
                else:
                    next_threshold = threshold  # Max level

        points_to_next = max(0, next_threshold - total_points)
        return current_level, current_title, points_to_next
