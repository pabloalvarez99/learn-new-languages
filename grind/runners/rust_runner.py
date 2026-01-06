"""Rust exercise runner using rustc directly."""

import subprocess
import tempfile
from pathlib import Path
from typing import Optional
import shutil
import os

from .base import Runner, RunResult


class RustRunner(Runner):
    """Runner for Rust exercises using rustc directly (no Cargo)."""

    def __init__(self, base_path: Path, timeout: int = 30):
        # Rust compilation can take longer
        super().__init__(base_path, timeout)
        self._rustc_path: Optional[str] = None

    def run(self, file_path: Path) -> RunResult:
        """Compile and run a Rust exercise file."""
        full_path = self.base_path / file_path

        if not full_path.exists():
            return RunResult(
                success=False,
                error=f"File not found: {file_path}"
            )

        if not self.is_available():
            return RunResult(
                success=False,
                error="rustc not found. Please install Rust: https://rustup.rs"
            )

        # Create temporary file for the compiled binary
        with tempfile.TemporaryDirectory() as temp_dir:
            # Determine output binary name
            if os.name == "nt":  # Windows
                output_path = Path(temp_dir) / "exercise.exe"
            else:
                output_path = Path(temp_dir) / "exercise"

            # Compile
            compile_result = self._compile(full_path, output_path)
            if not compile_result.success:
                return compile_result

            # Run
            return self._run_binary(output_path)

    def _compile(self, source_path: Path, output_path: Path) -> RunResult:
        """Compile the Rust source file."""
        try:
            result = subprocess.run(
                [
                    self._get_rustc(),
                    "--edition", "2021",
                    str(source_path),
                    "-o", str(output_path),
                ],
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

            if result.returncode != 0:
                return RunResult(
                    success=False,
                    stdout=result.stdout,
                    stderr=result.stderr,
                    return_code=result.returncode,
                    error="Compilation failed",
                )

            return RunResult(success=True)

        except subprocess.TimeoutExpired:
            return RunResult(
                success=False,
                error=f"Compilation timeout: took longer than {self.timeout}s",
                timed_out=True,
            )
        except Exception as e:
            return RunResult(
                success=False,
                error=f"Compilation error: {e}",
            )

    def _run_binary(self, binary_path: Path) -> RunResult:
        """Run the compiled binary."""
        try:
            result = subprocess.run(
                [str(binary_path)],
                capture_output=True,
                text=True,
                timeout=self.timeout,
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
                error=f"Execution timeout: took longer than {self.timeout}s",
                timed_out=True,
            )
        except Exception as e:
            return RunResult(
                success=False,
                error=f"Execution error: {e}",
            )

    def _get_rustc(self) -> str:
        """Get path to rustc."""
        if self._rustc_path is None:
            self._rustc_path = shutil.which("rustc") or "rustc"
        return self._rustc_path

    def is_available(self) -> bool:
        """Check if rustc is installed."""
        return shutil.which("rustc") is not None

    def get_version(self) -> Optional[str]:
        """Get rustc version."""
        if not self.is_available():
            return None

        try:
            result = subprocess.run(
                [self._get_rustc(), "--version"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass

        return None
