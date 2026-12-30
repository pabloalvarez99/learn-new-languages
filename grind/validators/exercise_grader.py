"""Grades one exercise, not just the file that contains it.

An exercise file prints a couple of results from ``main()`` and holds several
exercises. Comparing that output with the solution's says nothing about a
function ``main()`` never reaches, so a match only counts for the exercise when
the run really went through it.
"""

import ast
import re
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

from ..core.exercise import Exercise, Language
from ..core.scanner import RUST_FN_PATTERN
from ..runners.base import Runner, RunResult
from .output_validator import OutputValidator, ValidationResult

# Exit code of a run that was cut short inside the exercise's function.
REACHED = 97


class Verdict(Enum):
    """What a run says about an exercise."""

    CORRECT = "correct"
    INCORRECT = "incorrect"
    UNTOUCHED = "untouched"  # Still the placeholder the file ships with
    NOT_CHECKED = "not_checked"  # The output matches, but never used this function
    RUN_FAILED = "run_failed"
    NO_SOLUTION = "no_solution"


@dataclass
class Grade:
    """Result of grading an exercise."""

    verdict: Verdict
    run: RunResult
    validation: Optional[ValidationResult] = None


class ExerciseGrader:
    """Runs an exercise next to its solution and decides what that proves."""

    def __init__(self, base_path: Path, validator: Optional[OutputValidator] = None):
        self.base_path = base_path
        self.validator = validator or OutputValidator()

    def grade(self, exercise: Exercise, runner: Runner) -> Grade:
        """Grade a single exercise."""
        run = runner.run(exercise.file_path)
        if not run.success:
            return Grade(Verdict.RUN_FAILED, run)

        solution = runner.run(exercise.solution_path)
        if not solution.success:
            return Grade(Verdict.NO_SOLUTION, run)

        validation = self.compare(
            run.stdout, exercise.file_path, solution.stdout, exercise.solution_path
        )
        if not validation.success:
            return Grade(Verdict.INCORRECT, run, validation)
        if self.is_untouched(exercise):
            return Grade(Verdict.UNTOUCHED, run, validation)
        if not self.is_reached(exercise, runner):
            return Grade(Verdict.NOT_CHECKED, run, validation)
        return Grade(Verdict.CORRECT, run, validation)

    def compare(
        self, actual: str, actual_path: Path, expected: str, expected_path: Path
    ) -> ValidationResult:
        """Compare two outputs, ignoring which folder each file runs from."""
        return self.validator.validate(
            self._hide_location(actual, actual_path),
            self._hide_location(expected, expected_path),
        )

    def _hide_location(self, output: str, file_path: Path) -> str:
        folder = (self.base_path / file_path).parent
        for path in {str(folder), str(folder.resolve())}:
            output = output.replace(path, "<exercise folder>")
        return output

    def is_reached(self, exercise: Exercise, runner: Runner) -> bool:
        """Whether running the file executes the exercise's function."""
        source = (self.base_path / exercise.file_path).read_text(encoding="utf-8")
        if exercise.language == Language.PYTHON:
            probe = _stop_python(source, exercise.function_name)
        else:
            probe = _stop_rust(source, exercise.function_name)
        if probe is None:
            return False

        # A copy elsewhere: the learner's file is never modified.
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / exercise.file_name
            copy.write_text(probe, encoding="utf-8")
            return runner.run(copy).return_code == REACHED

    def is_untouched(self, exercise: Exercise) -> bool:
        """Whether a Python exercise still has its placeholder body.

        Some placeholders return the very value ``main()`` prints. If the
        solution has that same body there is nothing left to write.
        """
        if exercise.language != Language.PYTHON:
            return False
        written = _python_body(
            (self.base_path / exercise.file_path).read_text(encoding="utf-8"),
            exercise.function_name,
        )
        solved = _python_body(
            (self.base_path / exercise.solution_path).read_text(encoding="utf-8"),
            exercise.function_name,
        )
        if written is None or not _is_placeholder(written):
            return False
        return solved is None or [ast.dump(s) for s in written] != [
            ast.dump(s) for s in solved
        ]


def _find_python_function(source: str, name: str) -> Optional[ast.FunctionDef]:
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _python_body(source: str, name: str) -> Optional[list]:
    """Statements of a function, without its docstring."""
    node = _find_python_function(source, name)
    if node is None:
        return None
    return node.body[1:] if ast.get_docstring(node) is not None else node.body


def _is_placeholder(body: list) -> bool:
    """``pass``, or a single ``return`` of a fixed value or a bare argument."""
    if not body:
        return True
    if len(body) > 1:
        return False
    statement = body[0]
    if isinstance(statement, ast.Pass):
        return True
    if not isinstance(statement, ast.Return):
        return False
    allowed = (ast.Constant, ast.Name, ast.Tuple, ast.List, ast.Dict, ast.expr_context)
    return statement.value is None or all(
        isinstance(node, allowed) for node in ast.walk(statement.value)
    )


def _stop_python(source: str, name: str) -> Optional[str]:
    """Source that exits with ``REACHED`` as soon as the function runs."""
    node = _find_python_function(source, name)
    if node is None:
        return None
    first = node.body[0]
    row = min([first.lineno, *(d.lineno for d in getattr(first, "decorator_list", []))]) - 1
    # ast columns count UTF-8 bytes, not characters.
    lines = source.encode("utf-8").splitlines(keepends=True)
    before, after = lines[row][: first.col_offset], lines[row][first.col_offset:]
    stop = f"__import__('os')._exit({REACHED})".encode("utf-8")
    # A body on its own line gets one more line; "def f(): return 1" stays in one.
    joint = b"; " if before.strip() else b"\n" + before
    lines[row] = before + stop + joint + after
    return b"".join(lines).decode("utf-8")


def _stop_rust(source: str, name: str) -> Optional[str]:
    """Source that exits with ``REACHED`` as soon as the function runs."""
    for match in re.finditer(RUST_FN_PATTERN, source):
        if match.group(1) == name:
            stop = f" if std::hint::black_box(true) {{ std::process::exit({REACHED}) }} "
            return source[: match.end()] + stop + source[match.end():]
    return None
