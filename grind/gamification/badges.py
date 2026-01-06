"""Badge/achievement system."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Callable
import sqlite3


class BadgeCategory(Enum):
    """Badge categories."""
    PROGRESS = "progress"
    STREAK = "streak"
    SKILL = "skill"
    SPECIAL = "special"


@dataclass
class Badge:
    """Represents an achievement badge."""
    id: str
    name: str
    description: str
    category: BadgeCategory
    icon: str  # ASCII art or simple symbol
    points_reward: int = 0

    # For tracking unlock status
    earned_at: Optional[datetime] = None

    @property
    def is_earned(self) -> bool:
        return self.earned_at is not None


# All available badges
BADGES: Dict[str, Badge] = {
    # Progress badges
    "first_blood": Badge(
        id="first_blood",
        name="Primera Sangre",
        description="Completa tu primer ejercicio",
        category=BadgeCategory.PROGRESS,
        icon="[1]",
        points_reward=10,
    ),
    "getting_started": Badge(
        id="getting_started",
        name="Calentando",
        description="Completa 10 ejercicios",
        category=BadgeCategory.PROGRESS,
        icon="[10]",
        points_reward=25,
    ),
    "half_century": Badge(
        id="half_century",
        name="Medio Centenar",
        description="Completa 50 ejercicios",
        category=BadgeCategory.PROGRESS,
        icon="[50]",
        points_reward=50,
    ),
    "centurion": Badge(
        id="centurion",
        name="Centurion",
        description="Completa 100 ejercicios",
        category=BadgeCategory.PROGRESS,
        icon="[100]",
        points_reward=100,
    ),

    # Python badges
    "python_beginner": Badge(
        id="python_beginner",
        name="Python Novato",
        description="Completa un modulo completo de Python",
        category=BadgeCategory.SKILL,
        icon="[Py]",
        points_reward=30,
    ),
    "python_intermediate": Badge(
        id="python_intermediate",
        name="Python Intermedio",
        description="Completa 6 modulos de Python",
        category=BadgeCategory.SKILL,
        icon="[PY]",
        points_reward=75,
    ),
    "python_master": Badge(
        id="python_master",
        name="Maestro Python",
        description="Completa todos los modulos de Python",
        category=BadgeCategory.SKILL,
        icon="[PY!]",
        points_reward=200,
    ),

    # Rust badges
    "rust_beginner": Badge(
        id="rust_beginner",
        name="Rust Novato",
        description="Completa un modulo completo de Rust",
        category=BadgeCategory.SKILL,
        icon="[Rs]",
        points_reward=30,
    ),
    "rust_intermediate": Badge(
        id="rust_intermediate",
        name="Rust Intermedio",
        description="Completa 6 modulos de Rust",
        category=BadgeCategory.SKILL,
        icon="[RS]",
        points_reward=75,
    ),
    "rust_master": Badge(
        id="rust_master",
        name="Maestro Rust",
        description="Completa todos los modulos de Rust",
        category=BadgeCategory.SKILL,
        icon="[RS!]",
        points_reward=200,
    ),

    # Streak badges
    "three_day_streak": Badge(
        id="three_day_streak",
        name="Consistente",
        description="Practica 3 dias seguidos",
        category=BadgeCategory.STREAK,
        icon="[3d]",
        points_reward=15,
    ),
    "week_warrior": Badge(
        id="week_warrior",
        name="Guerrero Semanal",
        description="Practica 7 dias seguidos",
        category=BadgeCategory.STREAK,
        icon="[7d]",
        points_reward=35,
    ),
    "two_week_champion": Badge(
        id="two_week_champion",
        name="Campeon Quincenal",
        description="Practica 14 dias seguidos",
        category=BadgeCategory.STREAK,
        icon="[14d]",
        points_reward=70,
    ),
    "month_master": Badge(
        id="month_master",
        name="Maestro Mensual",
        description="Practica 30 dias seguidos",
        category=BadgeCategory.STREAK,
        icon="[30d]",
        points_reward=150,
    ),

    # Special badges
    "perfectionist": Badge(
        id="perfectionist",
        name="Perfeccionista",
        description="Completa 5 ejercicios a la primera sin hints",
        category=BadgeCategory.SPECIAL,
        icon="[*]",
        points_reward=40,
    ),
    "speed_demon": Badge(
        id="speed_demon",
        name="Demonio de Velocidad",
        description="Completa un ejercicio en menos de 1 minuto",
        category=BadgeCategory.SPECIAL,
        icon="[>>]",
        points_reward=25,
    ),
    "night_owl": Badge(
        id="night_owl",
        name="Buho Nocturno",
        description="Practica despues de medianoche",
        category=BadgeCategory.SPECIAL,
        icon="[OvO]",
        points_reward=15,
    ),
    "early_bird": Badge(
        id="early_bird",
        name="Madrugador",
        description="Practica antes de las 7am",
        category=BadgeCategory.SPECIAL,
        icon="[>o>]",
        points_reward=15,
    ),
}


class BadgeManager:
    """Manage badge unlocking and tracking."""

    def __init__(self, db_connection_factory):
        """Initialize with database connection factory."""
        self._connect = db_connection_factory
        self._init_badges_table()

    def _init_badges_table(self):
        """Ensure badges table exists."""
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS badges (
                    id TEXT PRIMARY KEY,
                    earned_at TEXT NOT NULL
                )
            """)
            conn.commit()

    def get_all_badges(self) -> List[Badge]:
        """Get all badges with their earned status."""
        badges = []
        earned = self._get_earned_badges()

        for badge_id, badge in BADGES.items():
            badge_copy = Badge(
                id=badge.id,
                name=badge.name,
                description=badge.description,
                category=badge.category,
                icon=badge.icon,
                points_reward=badge.points_reward,
                earned_at=earned.get(badge_id),
            )
            badges.append(badge_copy)

        return badges

    def get_earned_badges(self) -> List[Badge]:
        """Get only earned badges."""
        return [b for b in self.get_all_badges() if b.is_earned]

    def _get_earned_badges(self) -> Dict[str, datetime]:
        """Get dict of earned badge IDs to earned dates."""
        with self._connect() as conn:
            cursor = conn.execute("SELECT id, earned_at FROM badges")
            return {
                row[0]: datetime.fromisoformat(row[1])
                for row in cursor.fetchall()
            }

    def unlock_badge(self, badge_id: str) -> Optional[Badge]:
        """
        Unlock a badge if not already earned.

        Returns the badge if newly unlocked, None if already earned or not found.
        """
        if badge_id not in BADGES:
            return None

        earned = self._get_earned_badges()
        if badge_id in earned:
            return None

        now = datetime.now()
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO badges (id, earned_at) VALUES (?, ?)",
                (badge_id, now.isoformat())
            )
            conn.commit()

        badge = BADGES[badge_id]
        return Badge(
            id=badge.id,
            name=badge.name,
            description=badge.description,
            category=badge.category,
            icon=badge.icon,
            points_reward=badge.points_reward,
            earned_at=now,
        )

    def check_and_unlock(
        self,
        completed_count: int,
        current_streak: int,
        python_modules_completed: int,
        rust_modules_completed: int,
        perfect_exercises: int,
        fastest_time_seconds: int,
    ) -> List[Badge]:
        """
        Check conditions and unlock any earned badges.

        Returns list of newly unlocked badges.
        """
        newly_unlocked = []
        hour = datetime.now().hour

        # Progress badges
        if completed_count >= 1:
            if b := self.unlock_badge("first_blood"):
                newly_unlocked.append(b)
        if completed_count >= 10:
            if b := self.unlock_badge("getting_started"):
                newly_unlocked.append(b)
        if completed_count >= 50:
            if b := self.unlock_badge("half_century"):
                newly_unlocked.append(b)
        if completed_count >= 100:
            if b := self.unlock_badge("centurion"):
                newly_unlocked.append(b)

        # Python badges
        if python_modules_completed >= 1:
            if b := self.unlock_badge("python_beginner"):
                newly_unlocked.append(b)
        if python_modules_completed >= 6:
            if b := self.unlock_badge("python_intermediate"):
                newly_unlocked.append(b)
        if python_modules_completed >= 12:
            if b := self.unlock_badge("python_master"):
                newly_unlocked.append(b)

        # Rust badges
        if rust_modules_completed >= 1:
            if b := self.unlock_badge("rust_beginner"):
                newly_unlocked.append(b)
        if rust_modules_completed >= 6:
            if b := self.unlock_badge("rust_intermediate"):
                newly_unlocked.append(b)
        if rust_modules_completed >= 12:
            if b := self.unlock_badge("rust_master"):
                newly_unlocked.append(b)

        # Streak badges
        if current_streak >= 3:
            if b := self.unlock_badge("three_day_streak"):
                newly_unlocked.append(b)
        if current_streak >= 7:
            if b := self.unlock_badge("week_warrior"):
                newly_unlocked.append(b)
        if current_streak >= 14:
            if b := self.unlock_badge("two_week_champion"):
                newly_unlocked.append(b)
        if current_streak >= 30:
            if b := self.unlock_badge("month_master"):
                newly_unlocked.append(b)

        # Special badges
        if perfect_exercises >= 5:
            if b := self.unlock_badge("perfectionist"):
                newly_unlocked.append(b)
        if fastest_time_seconds > 0 and fastest_time_seconds < 60:
            if b := self.unlock_badge("speed_demon"):
                newly_unlocked.append(b)
        if hour >= 0 and hour < 5:
            if b := self.unlock_badge("night_owl"):
                newly_unlocked.append(b)
        if hour >= 5 and hour < 7:
            if b := self.unlock_badge("early_bird"):
                newly_unlocked.append(b)

        return newly_unlocked

    def get_badge_count(self) -> tuple[int, int]:
        """Get (earned_count, total_count)."""
        earned = len(self._get_earned_badges())
        total = len(BADGES)
        return earned, total
