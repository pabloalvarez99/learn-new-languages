"""Module model representing a learning unit."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from .exercise import Exercise, Language, Difficulty


@dataclass
class Module:
    """Represents a learning module (e.g., 04_Funciones)."""

    id: str  # e.g., "04_Funciones"
    language: Language
    name: str  # e.g., "Funciones"
    number: int  # e.g., 4
    exercises: List[Exercise] = field(default_factory=list)

    @property
    def path(self) -> Path:
        """Path to the module directory."""
        lang_folder = "PYTHON" if self.language == Language.PYTHON else "RUST"
        return Path(lang_folder) / self.id

    @property
    def readme_path(self) -> Path:
        """Path to the module README."""
        return self.path / "README.md"

    @property
    def total_exercises(self) -> int:
        """Total number of exercises in this module."""
        return len(self.exercises)

    @property
    def completed_exercises(self) -> int:
        """Number of completed exercises."""
        from .exercise import ExerciseStatus
        return sum(1 for e in self.exercises if e.status == ExerciseStatus.COMPLETED)

    @property
    def progress_percentage(self) -> float:
        """Completion percentage (0-100)."""
        if self.total_exercises == 0:
            return 0.0
        return (self.completed_exercises / self.total_exercises) * 100

    def get_exercises_by_difficulty(self, difficulty: Difficulty) -> List[Exercise]:
        """Get all exercises of a specific difficulty."""
        return [e for e in self.exercises if e.difficulty == difficulty]

    def get_next_pending(self) -> Optional[Exercise]:
        """Get the next pending exercise."""
        from .exercise import ExerciseStatus
        for exercise in self.exercises:
            if exercise.status == ExerciseStatus.PENDING:
                return exercise
        return None

    @classmethod
    def from_path(cls, path: Path, language: Language) -> "Module":
        """Create a module from a directory path."""
        module_id = path.name  # e.g., "04_Funciones"

        # Parse number and name from module_id
        parts = module_id.split("_", 1)
        try:
            number = int(parts[0])
            name = parts[1] if len(parts) > 1 else module_id
        except ValueError:
            number = 0
            name = module_id

        return cls(
            id=module_id,
            language=language,
            name=name.replace("_", " "),
            number=number,
        )

    def __str__(self) -> str:
        return f"{self.id} ({self.completed_exercises}/{self.total_exercises})"
