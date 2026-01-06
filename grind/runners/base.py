"""Base runner interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class RunResult:
    """Result of running an exercise."""

    success: bool
    stdout: str = ""
    stderr: str = ""
    error: Optional[str] = None
    return_code: int = 0
    timed_out: bool = False

    @property
    def output(self) -> str:
        """Combined output (stdout + stderr if error)."""
        if self.success:
            return self.stdout.strip()
        return f"{self.stdout}\n{self.stderr}".strip()


class Runner(ABC):
    """Abstract base class for exercise runners."""

    def __init__(self, base_path: Path, timeout: int = 10):
        self.base_path = base_path
        self.timeout = timeout

    @abstractmethod
    def run(self, file_path: Path) -> RunResult:
        """Run an exercise file and return the result."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the runner's language is available."""
        pass

    @abstractmethod
    def get_version(self) -> Optional[str]:
        """Get the language/compiler version."""
        pass
