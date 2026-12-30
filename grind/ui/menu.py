"""Interactive menu system."""

from pathlib import Path
from typing import Optional, List, Callable

from rich.console import Console
from rich.panel import Panel
from rich import box

from ..core.exercise import Exercise, Language, Difficulty
from ..core.scanner import ExerciseScanner
from ..db.database import Database
from ..runners.python_runner import PythonRunner
from ..runners.rust_runner import RustRunner
from ..validators.exercise_grader import ExerciseGrader, Grade, Verdict
from .display import Display


class Menu:
    """Interactive menu for navigating exercises."""

    def __init__(self, base_path: Path, db: Database):
        self.base_path = base_path
        self.db = db
        self.display = Display()
        self.console = Console()
        self.scanner = ExerciseScanner(base_path)
        self.grader = ExerciseGrader(base_path)

        # Initialize runners
        self.python_runner = PythonRunner(base_path)
        self.rust_runner = RustRunner(base_path)

    def main_menu(self):
        """Display the main menu."""
        while True:
            self.display.clear()
            stats = self.db.get_stats()

            # Header with stats
            self.display.header(
                "GRIND - Learn by Doing",
                f"Streak: {stats.current_streak} days | Points: {stats.total_points}"
            )

            self.console.print()

            # Get progress for both languages
            python_progress = self.db.get_progress_by_module(Language.PYTHON)
            rust_progress = self.db.get_progress_by_module(Language.RUST)

            python_total = sum(p["total"] for p in python_progress.values())
            python_completed = sum(p["completed"] for p in python_progress.values())
            rust_total = sum(p["total"] for p in rust_progress.values())
            rust_completed = sum(p["completed"] for p in rust_progress.values())

            python_pct = (python_completed / python_total * 100) if python_total else 0
            rust_pct = (rust_completed / rust_total * 100) if rust_total else 0

            # Menu options
            self.console.print(f"[bold cyan][1][/bold cyan] Python ({python_completed}/{python_total} - {python_pct:.0f}%)")
            self.console.print(f"[bold cyan][2][/bold cyan] Rust ({rust_completed}/{rust_total} - {rust_pct:.0f}%)")
            self.console.print()
            self.console.print("[bold cyan][3][/bold cyan] Statistics")
            self.console.print("[bold cyan][4][/bold cyan] Scan exercises")
            self.console.print()
            self.console.print("[bold cyan][0][/bold cyan] Exit")
            self.console.print()

            choice = self.display.prompt("Select option")

            if choice == "1":
                self.language_menu(Language.PYTHON)
            elif choice == "2":
                self.language_menu(Language.RUST)
            elif choice == "3":
                self.stats_menu()
            elif choice == "4":
                self.scan_exercises()
            elif choice == "0" or choice.lower() == "q":
                self.display.info("Goodbye! Keep grinding!")
                break

    def language_menu(self, language: Language):
        """Display menu for a specific language."""
        while True:
            self.display.clear()
            lang_name = "Python" if language == Language.PYTHON else "Rust"
            progress = self.db.get_progress_by_module(language)

            self.display.header(f"{lang_name} Modules")
            self.console.print()
            self.display.show_modules(language, progress)
            self.console.print()
            self.console.print("[bold cyan][b][/bold cyan] Back")
            self.console.print()

            choice = self.display.prompt("Enter module number (e.g., 04)")

            if choice.lower() == "b":
                break

            # Try to find matching module
            matching = [m for m in progress.keys() if m.startswith(choice)]
            if matching:
                self.module_menu(language, matching[0])
            else:
                self.display.error(f"Module {choice} not found")
                self.console.input("Press Enter to continue...")

    def module_menu(self, language: Language, module_id: str):
        """Display menu for a specific module."""
        while True:
            self.display.clear()
            lang_name = "Python" if language == Language.PYTHON else "Rust"

            # Get exercises for this module
            exercises = self._get_module_exercises(language, module_id)

            self.display.header(
                f"{lang_name} > {module_id}",
                f"{len(exercises)} exercises"
            )
            self.console.print()

            # Group by difficulty
            by_difficulty = {}
            for ex in exercises:
                diff = ex.difficulty.value
                if diff not in by_difficulty:
                    by_difficulty[diff] = []
                by_difficulty[diff].append(ex)

            idx = 1
            exercise_map = {}
            for diff_name, diff_exercises in by_difficulty.items():
                completed = sum(1 for e in diff_exercises if self._is_completed(e.id))
                total = len(diff_exercises)
                pct = (completed / total * 100) if total else 0

                bar = self.display._progress_bar(pct, 8)
                self.console.print(f"[bold cyan][{idx}][/bold cyan] {diff_name.capitalize()}: {bar} ({completed}/{total})")

                for e in diff_exercises:
                    exercise_map[str(idx)] = e
                    idx += 1

            self.console.print()
            self.console.print("[bold cyan][l][/bold cyan] List all exercises")
            self.console.print("[bold cyan][b][/bold cyan] Back")
            self.console.print()

            choice = self.display.prompt("Select (number or command)")

            if choice.lower() == "b":
                break
            elif choice.lower() == "l":
                self.list_exercises(exercises)
            elif choice in exercise_map:
                # This would need more work to map difficulty to exercise
                pass
            else:
                # Try to find by function name
                for ex in exercises:
                    if ex.function_name.lower().startswith(choice.lower()):
                        self.exercise_menu(ex)
                        break

    def list_exercises(self, exercises: List[Exercise]):
        """List all exercises in a module."""
        self.display.clear()
        self.console.print()

        for i, ex in enumerate(exercises, 1):
            status_icon = "[x]" if self._is_completed(ex.id) else "[ ]"
            status_color = "green" if self._is_completed(ex.id) else "dim"
            self.console.print(
                f"[{status_color}]{status_icon}[/{status_color}] "
                f"[bold cyan]{i:2}[/bold cyan]. "
                f"[yellow]{ex.function_name}[/yellow] "
                f"[dim]({ex.difficulty.value}, {ex.points}pts)[/dim]"
            )

        self.console.print()
        choice = self.display.prompt("Enter number to start, or 'b' to go back")

        if choice.lower() != "b":
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(exercises):
                    self.exercise_menu(exercises[idx])
            except ValueError:
                pass

    def exercise_menu(self, exercise: Exercise):
        """Display menu for a specific exercise."""
        while True:
            self.display.clear()

            # Load exercise code
            code = self._load_code(exercise)
            self.display.show_exercise(exercise, code)

            self.console.print()
            self.display.show_commands([
                ("r", "Run and validate"),
                ("s", "Show solution"),
                ("n", "Next exercise"),
                ("b", "Back"),
            ])
            self.console.print()

            choice = self.display.prompt("Action")

            if choice.lower() == "r":
                self.run_exercise(exercise)
            elif choice.lower() == "s":
                self.show_solution(exercise)
            elif choice.lower() == "n":
                # TODO: Get next exercise
                break
            elif choice.lower() == "b":
                break

    def run_exercise(self, exercise: Exercise):
        """Run and validate an exercise."""
        self.console.print()
        self.display.info("Running exercise...")

        # Select runner based on language
        runner = self.python_runner if exercise.language == Language.PYTHON else self.rust_runner

        grade = self.grader.grade(exercise, runner)

        if grade.verdict == Verdict.RUN_FAILED:
            if grade.run.timed_out:
                self.display.error("Timeout! Your code took too long to run.")
            else:
                self.display.error("Execution failed:")
                self.console.print(grade.run.stderr or grade.run.error, markup=False)
        elif grade.verdict == Verdict.CORRECT:
            self.display.show_validation_result(True, grade.validation.message)
            self.db.mark_completed(exercise.id, exercise.points)
            self.display.success(f"+{exercise.points} points!")
        elif grade.verdict == Verdict.INCORRECT:
            self.display.show_validation_result(
                False, grade.validation.message, grade.validation.diff
            )
            self.db.mark_attempted(exercise.id)
        elif grade.verdict == Verdict.UNTOUCHED:
            self.display.warning(
                f"{exercise.function_name} still has its placeholder. "
                "The output matches by coincidence, so it does not count yet."
            )
        else:
            self._offer_manual_completion(exercise, grade)

        self.console.input("\nPress Enter to continue...")

    def _offer_manual_completion(self, exercise: Exercise, grade: Grade):
        """Let the learner close an exercise the program cannot check."""
        if grade.verdict == Verdict.NOT_CHECKED:
            self.display.warning(
                f"Not checked: running this file never calls {exercise.function_name}, "
                "so its output says nothing about your answer."
            )
        else:
            self.display.warning("Could not run solution for comparison")
            self.console.print(f"Your output:\n{grade.run.stdout}", markup=False)

        self.console.print("Compare your code with the solution (option s) before closing it.")
        answer = self.display.prompt("Mark it as done, without points? (y/N)")
        if answer.strip().lower() == "y":
            self.db.mark_completed(exercise.id, 0)
            self.display.success("Marked as done (0 points)")
        else:
            self.db.mark_attempted(exercise.id)

    def show_solution(self, exercise: Exercise):
        """Show the solution for an exercise."""
        self.display.clear()
        solution_path = self.base_path / exercise.solution_path

        if solution_path.exists():
            code = solution_path.read_text(encoding="utf-8")
            self.display.show_exercise(exercise, code)
            self.console.print("\n[bold yellow]This is the solution. Try to understand it![/bold yellow]")
        else:
            self.display.error(f"Solution not found: {exercise.solution_path}")

        self.console.input("\nPress Enter to continue...")

    def stats_menu(self):
        """Display detailed statistics."""
        self.display.clear()
        stats = self.db.get_stats()
        python_progress = self.db.get_progress_by_module(Language.PYTHON)
        rust_progress = self.db.get_progress_by_module(Language.RUST)

        self.display.header("Statistics")
        self.console.print()
        self.display.show_stats(stats, python_progress, rust_progress)
        self.console.print()

        self.console.input("Press Enter to continue...")

    def scan_exercises(self):
        """Scan and sync exercises from files."""
        self.display.info("Scanning exercises...")

        exercises = self.scanner.scan_all()
        self.db.sync_exercises(exercises)

        python_count = len([e for e in exercises if e.language == Language.PYTHON])
        rust_count = len([e for e in exercises if e.language == Language.RUST])

        self.display.success(f"Found {len(exercises)} exercises:")
        self.console.print(f"  - Python: {python_count}")
        self.console.print(f"  - Rust: {rust_count}")

        self.console.input("\nPress Enter to continue...")

    def _get_module_exercises(self, language: Language, module_id: str) -> List[Exercise]:
        """Get all exercises for a module."""
        all_exercises = self.scanner.scan_language(language)
        return [e for e in all_exercises if e.module_id == module_id]

    def _is_completed(self, exercise_id: str) -> bool:
        """Check if an exercise is completed."""
        from ..core.exercise import ExerciseStatus
        progress = self.db.get_progress(exercise_id)
        return progress and progress.status == ExerciseStatus.COMPLETED

    def _load_code(self, exercise: Exercise) -> Optional[str]:
        """Load code for an exercise."""
        file_path = self.base_path / exercise.file_path
        if file_path.exists():
            try:
                return file_path.read_text(encoding="utf-8")
            except Exception:
                return None
        return None
