"""What the program accepts, rejects and rewards, seen from the menu."""

import re
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from grind.cli import app
from grind.core.exercise import Language
from grind.core.scanner import ExerciseScanner
from grind.db.database import Database
from grind.ui.menu import Menu

ROOT = Path(__file__).resolve().parent.parent
needs_rust = pytest.mark.skipif(shutil.which("rustc") is None, reason="needs rustc")


@pytest.fixture
def course(tmp_path):
    """A copy of the course: running the exercises writes files next to them."""
    for folder in ("PYTHON", "RUST", "SOLUCIONES"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    return tmp_path


class Session:
    """The menu, with the keyboard replaced by a fixed answer."""

    def __init__(self, base_path, answer=""):
        self.exercises = ExerciseScanner(base_path).scan_all()
        self.db = Database(base_path / "data" / "grind.db")
        self.db.sync_exercises(self.exercises)
        self.menu = Menu(base_path, self.db)
        self.menu.console.input = lambda *_: answer
        self.menu.display.console.input = lambda *_: answer

    def run(self, file, function):
        exercise = next(
            e for e in self.exercises
            if e.file_path == Path(file) and e.function_name == function
        )
        self.menu.run_exercise(exercise)
        return self.db.get_progress(exercise.id)


def solve(base_path, file):
    """Write the official solution as the learner's answer."""
    path = Path(file)
    solution = base_path / "SOLUCIONES" / path.with_name(f"{path.stem}_solucion{path.suffix}")
    (base_path / path).write_text(solution.read_text(encoding="utf-8"), encoding="utf-8")


def by_file(base_path, language):
    files = {}
    for exercise in ExerciseScanner(base_path).scan_language(language):
        files.setdefault(exercise.file_path, []).append(exercise)
    return files


def test_no_python_exercise_is_rewarded_as_shipped(course):
    session = Session(course)
    for exercise in session.exercises:
        if exercise.language == Language.PYTHON:
            session.menu.run_exercise(exercise)
    assert session.db.get_stats().total_points == 0


def test_the_official_python_solutions_are_never_rejected(course):
    session = Session(course)
    rejected = []
    for file, exercises in by_file(course, Language.PYTHON).items():
        solve(course, file)
        session.menu.display.show_validation_result = (
            lambda ok, *_, name=str(file): ok or rejected.append(name)
        )
        session.menu.run_exercise(exercises[0])
    assert rejected == []


def test_a_solved_exercise_earns_its_points(course):
    session = Session(course)
    solve(course, "PYTHON/07_Errores_Testing/ejercicios_extra.py")
    progress = session.run("PYTHON/07_Errores_Testing/ejercicios_extra.py", "validar_rango")
    assert (progress.status.value, progress.points_earned) == ("completed", 40)


def test_a_function_main_never_calls_earns_nothing(course):
    session = Session(course)
    solve(course, "PYTHON/07_Errores_Testing/ejercicios_extra.py")
    progress = session.run("PYTHON/07_Errores_Testing/ejercicios_extra.py", "promedio")
    assert (progress.status.value, progress.points_earned) == ("attempted", 0)


def test_an_unchecked_exercise_can_be_closed_without_points(course):
    session = Session(course, answer="y")
    solve(course, "PYTHON/07_Errores_Testing/ejercicios_extra.py")
    progress = session.run("PYTHON/07_Errores_Testing/ejercicios_extra.py", "promedio")
    assert (progress.status.value, progress.points_earned) == ("completed", 0)


@pytest.mark.parametrize("body", [
    "    for n in [1]:\n        return n",
    "    @staticmethod\n    def g():\n        return 1\n    return g()",
    '    """Con ñandú."""; return 1',
])
def test_the_function_is_found_whatever_its_body_starts_with(course, body):
    folder = course / "PYTHON" / "99_Prueba"
    (course / "SOLUCIONES" / "PYTHON" / "99_Prueba").mkdir()
    folder.mkdir()
    source = f"def f():\n    # TODO\n{body}\n\n\nprint(f())\n"
    (folder / "ejercicios.py").write_text(source, encoding="utf-8")
    (course / "SOLUCIONES/PYTHON/99_Prueba/ejercicios_solucion.py").write_text(source, encoding="utf-8")
    assert Session(course).run("PYTHON/99_Prueba/ejercicios.py", "f").points_earned == 10


def test_grind_run_names_what_the_output_does_not_check(course, monkeypatch):
    monkeypatch.chdir(course)
    result = CliRunner().invoke(app, ["run", "PYTHON/07_Errores_Testing/ejercicios_extra.py"])
    text = re.sub(r"\s+", " ", result.output)
    assert "does not check: " in text
    assert "dividir_seguro" in text.split("does not check: ")[1]


@needs_rust
def test_a_rust_function_main_never_calls_earns_nothing(course):
    session = Session(course)
    file = "RUST/06_Colecciones/ejercicios_extra.rs"
    solve(course, file)
    assert session.run(file, "cola").points_earned == 40
    assert session.run(file, "rotar").points_earned == 0


@needs_rust
def test_every_rust_solution_runs_and_prints_the_same_each_time(course):
    session = Session(course)
    runner = session.menu.rust_runner
    broken = []
    for solution in sorted((course / "SOLUCIONES" / "RUST").rglob("*.rs")):
        file = solution.relative_to(course)
        # Four runs: two keys of a HashMap come out in the same order half the time.
        runs = [runner.run(file) for _ in range(4)]
        if not all(r.success for r in runs) or len({r.stdout for r in runs}) > 1:
            broken.append(str(file))
    assert broken == []
