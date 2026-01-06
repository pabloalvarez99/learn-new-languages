"""Exercise and related models."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional
from datetime import datetime


class Language(Enum):
    """Supported programming languages."""
    PYTHON = "python"
    RUST = "rust"

    @classmethod
    def from_extension(cls, ext: str) -> "Language":
        """Get language from file extension."""
        mapping = {".py": cls.PYTHON, ".rs": cls.RUST}
        return mapping.get(ext.lower(), cls.PYTHON)


class Difficulty(Enum):
    """Exercise difficulty levels."""
    BASICO = "basico"
    INTERMEDIO = "intermedio"
    AVANZADO = "avanzado"
    EXTRA = "extra"
    INTEGRACION = "integracion"

    @classmethod
    def from_filename(cls, filename: str) -> "Difficulty":
        """Infer difficulty from filename."""
        name = filename.lower()
        if "basico" in name:
            return cls.BASICO
        elif "intermedio" in name:
            return cls.INTERMEDIO
        elif "avanzado" in name:
            return cls.AVANZADO
        elif "extra" in name:
            return cls.EXTRA
        elif "integracion" in name:
            return cls.INTEGRACION
        return cls.BASICO  # Default

    @property
    def points(self) -> int:
        """Base points for this difficulty."""
        return {
            self.BASICO: 10,
            self.INTERMEDIO: 20,
            self.AVANZADO: 30,
            self.EXTRA: 40,
            self.INTEGRACION: 50,
        }[self]


class ExerciseStatus(Enum):
    """Exercise completion status."""
    PENDING = "pending"
    ATTEMPTED = "attempted"
    COMPLETED = "completed"


@dataclass
class Exercise:
    """Represents a single exercise with a TODO to complete."""

    id: str  # e.g., "python:04_Funciones:ejercicios:es_primo"
    language: Language
    module_id: str  # e.g., "04_Funciones"
    file_name: str  # e.g., "ejercicios.py"
    function_name: str  # e.g., "es_primo"
    difficulty: Difficulty
    description: str = ""
    line_number: int = 0

    # Runtime state (not persisted in exercise, but in progress table)
    status: ExerciseStatus = field(default=ExerciseStatus.PENDING, compare=False)
    attempts: int = field(default=0, compare=False)

    @property
    def points(self) -> int:
        """Base points for completing this exercise."""
        return self.difficulty.points

    @property
    def file_path(self) -> Path:
        """Full path to the exercise file."""
        lang_folder = "PYTHON" if self.language == Language.PYTHON else "RUST"
        return Path(lang_folder) / self.module_id / self.file_name

    @property
    def solution_path(self) -> Path:
        """Path to the solution file."""
        lang_folder = "PYTHON" if self.language == Language.PYTHON else "RUST"
        ext = ".py" if self.language == Language.PYTHON else ".rs"
        base_name = self.file_name.replace(ext, f"_solucion{ext}")
        return Path("SOLUCIONES") / lang_folder / self.module_id / base_name

    @classmethod
    def create_id(
        cls,
        language: Language,
        module_id: str,
        file_name: str,
        function_name: str
    ) -> str:
        """Create a unique exercise ID."""
        return f"{language.value}:{module_id}:{file_name}:{function_name}"

    def __str__(self) -> str:
        return f"{self.module_id}/{self.file_name}::{self.function_name}"
