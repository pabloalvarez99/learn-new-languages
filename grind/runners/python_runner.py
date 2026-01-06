"""Python exercise runner."""

import subprocess
import sys
from pathlib import Path
from typing import Optional

from .base import Runner, RunResult


class PythonRunner(Runner):
    """Runner for Python exercises."""

    def run(self, file_path: Path) -> RunResult:
        """Run a Python exercise file."""
        full_path = self.base_path / file_path

        if not full_path.exists():
            return RunResult(
                success=False,
                error=f"File not found: {file_path}"
            )

        try:
            result = subprocess.run(
                [sys.executable, str(full_path)],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=str(full_path.parent),
            )

            return RunResult(
                success=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                return_code=result.returncode,
            )

        except subprocess.TimeoutExpired:
            return RunResult(
                success=False,
                error=f"Timeout: exercise took longer than {self.timeout} seconds",
                timed_out=True,
            )
        except Exception as e:
            return RunResult(
                success=False,
                error=f"Error running exercise: {e}",
            )

    def is_available(self) -> bool:
        """Python is always available (we're running in Python)."""
        return True

    def get_version(self) -> Optional[str]:
        """Get Python version."""
        return f"Python {sys.version.split()[0]}"
