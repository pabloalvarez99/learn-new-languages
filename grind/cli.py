"""CLI commands using Typer."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from .core.exercise import Language
from .core.scanner import ExerciseScanner
from .db.database import Database
from .runners.python_runner import PythonRunner
from .runners.rust_runner import RustRunner
from .validators.exercise_grader import ExerciseGrader
from .ui.display import Display
from .ui.menu import Menu
from .gamification.points import PointsCalculator
from .gamification.badges import BadgeManager, BADGES
from .gamification.streaks import StreakManager

app = typer.Typer(
    name="grind",
    help="Learn Python and Rust by doing exercises",
    add_completion=False,
)

console = Console()


def get_base_path() -> Path:
    """Get the base path for exercises."""
    # Try current directory first
    cwd = Path.cwd()
    if (cwd / "PYTHON").exists() or (cwd / "RUST").exists():
        return cwd

    # Try parent directories
    for parent in cwd.parents:
        if (parent / "PYTHON").exists() or (parent / "RUST").exists():
            return parent

    return cwd


def get_database() -> Database:
    """Get database instance."""
    base_path = get_base_path()
    db_path = base_path / "data" / "grind.db"
    return Database(db_path)


@app.command()
def interactive():
    """Start interactive mode (default)."""
    base_path = get_base_path()
    db = get_database()
    display = Display()

    # Initial scan
    display.info("Scanning exercises...")
    scanner = ExerciseScanner(base_path)
    exercises = scanner.scan_all()
    db.sync_exercises(exercises)
    display.success(f"Found {len(exercises)} exercises")

    # Start menu
    menu = Menu(base_path, db)
    menu.main_menu()


@app.command("list")
def list_modules(
    language: Optional[str] = typer.Argument(None, help="python or rust")
):
    """List all modules and their progress."""
    base_path = get_base_path()
    db = get_database()
    display = Display()

    # Scan exercises first
    scanner = ExerciseScanner(base_path)
    exercises = scanner.scan_all()
    db.sync_exercises(exercises)

    if language:
        lang = Language.PYTHON if language.lower() == "python" else Language.RUST
        progress = db.get_progress_by_module(lang)
        display.show_modules(lang, progress)
    else:
        # Show both
        for lang in [Language.PYTHON, Language.RUST]:
            progress = db.get_progress_by_module(lang)
            if progress:
                display.show_modules(lang, progress)
                console.print()


@app.command()
def run(
    file: Path = typer.Argument(..., help="Path to exercise file"),
):
    """Run and validate an exercise file."""
    base_path = get_base_path()
    db = get_database()
    display = Display()
    grader = ExerciseGrader(base_path)

    full_path = base_path / file if not file.is_absolute() else file

    if not full_path.exists():
        display.error(f"File not found: {file}")
        raise typer.Exit(1)

    # Determine language
    ext = full_path.suffix.lower()
    if ext == ".py":
        runner = PythonRunner(base_path)
        lang = Language.PYTHON
    elif ext == ".rs":
        runner = RustRunner(base_path)
        lang = Language.RUST
    else:
        display.error(f"Unsupported file type: {ext}")
        raise typer.Exit(1)

    display.info(f"Running {file}...")

    # Run user's code
    relative_path = full_path.relative_to(base_path) if full_path.is_relative_to(base_path) else file
    result = runner.run(relative_path)

    if not result.success:
        display.error("Execution failed:")
        console.print(result.stderr or result.error)
        raise typer.Exit(1)

    console.print("\n[bold]Output:[/bold]")
    console.print(result.stdout)

    # Try to find and run solution
    solution_path = _find_solution(full_path, base_path)
    if solution_path and solution_path.exists():
        display.info("Comparing with solution...")
        solution_relative = solution_path.relative_to(base_path)
        solution_result = runner.run(solution_relative)

        if solution_result.success:
            validation = grader.compare(
                result.stdout, relative_path, solution_result.stdout, solution_relative
            )
            display.show_validation_result(
                validation.success,
                validation.message,
                validation.diff
            )
            if validation.success:
                _warn_unproven(full_path, lang, base_path, grader, runner, display)
        else:
            display.warning("Could not run solution for comparison")


@app.command()
def stats():
    """Show statistics and gamification info."""
    db = get_database()
    display = Display()
    points_calc = PointsCalculator()
    badge_mgr = BadgeManager(db.get_connection_factory())
    streak_mgr = StreakManager(db.get_connection_factory())

    s = db.get_stats()
    streak_info = streak_mgr.get_streak_info()
    level, title, pts_to_next = points_calc.get_level(s.total_points)
    earned_badges, total_badges = badge_mgr.get_badge_count()

    console.print()
    console.print("[bold cyan]== STATISTICS ==[/bold cyan]")
    console.print()
    console.print(f"[bold]Level:[/bold] {level} - {title}")
    console.print(f"[bold]Points:[/bold] {s.total_points} ({pts_to_next} to next level)")
    console.print()
    console.print(f"[bold]Exercises:[/bold] {s.completed_exercises}/{s.total_exercises} ({s.completion_percentage:.1f}%)")
    console.print(f"[bold]Badges:[/bold] {earned_badges}/{total_badges}")
    console.print()
    console.print(f"[bold]Current Streak:[/bold] {streak_info.current} days")
    console.print(f"[bold]Longest Streak:[/bold] {streak_info.longest} days")
    console.print(f"[bold]Today:[/bold] {streak_info.today_completed} exercises")
    console.print()

    # Weekly activity
    weekly = streak_mgr.get_weekly_activity()
    week_str = " ".join(f"[{'green' if c > 0 else 'dim'}]{d}:{c}[/]" for d, c in weekly)
    console.print(f"[bold]This Week:[/bold] {week_str}")
    console.print()


@app.command()
def badges():
    """Show all badges and achievements."""
    db = get_database()
    badge_mgr = BadgeManager(db.get_connection_factory())

    all_badges = badge_mgr.get_all_badges()
    earned = [b for b in all_badges if b.is_earned]
    locked = [b for b in all_badges if not b.is_earned]

    console.print()
    console.print(f"[bold cyan]== BADGES ({len(earned)}/{len(all_badges)}) ==[/bold cyan]")
    console.print()

    if earned:
        console.print("[bold green]Earned:[/bold green]")
        for badge in earned:
            date_str = badge.earned_at.strftime("%Y-%m-%d") if badge.earned_at else ""
            console.print(f"  {badge.icon} [bold]{badge.name}[/bold] - {badge.description} [dim]({date_str})[/dim]")
        console.print()

    console.print("[dim]Locked:[/dim]")
    for badge in locked[:10]:  # Show first 10 locked
        console.print(f"  [dim]{badge.icon} {badge.name} - {badge.description}[/dim]")

    if len(locked) > 10:
        console.print(f"  [dim]... and {len(locked) - 10} more[/dim]")
    console.print()


@app.command()
def scan():
    """Scan exercises and sync to database."""
    base_path = get_base_path()
    db = get_database()
    display = Display()

    display.info("Scanning exercises...")

    scanner = ExerciseScanner(base_path)
    exercises = scanner.scan_all()
    db.sync_exercises(exercises)

    python_count = len([e for e in exercises if e.language == Language.PYTHON])
    rust_count = len([e for e in exercises if e.language == Language.RUST])

    display.success(f"Found {len(exercises)} exercises:")
    console.print(f"  - Python: {python_count}")
    console.print(f"  - Rust: {rust_count}")


@app.command()
def start(
    language: str = typer.Argument(..., help="python or rust"),
    module: str = typer.Argument(..., help="Module number (e.g., 04)"),
):
    """Start a specific module."""
    base_path = get_base_path()
    db = get_database()
    display = Display()

    # Scan first
    scanner = ExerciseScanner(base_path)
    exercises = scanner.scan_all()
    db.sync_exercises(exercises)

    lang = Language.PYTHON if language.lower() == "python" else Language.RUST

    # Find matching module
    progress = db.get_progress_by_module(lang)
    matching = [m for m in progress.keys() if m.startswith(module)]

    if not matching:
        display.error(f"Module {module} not found for {language}")
        raise typer.Exit(1)

    module_id = matching[0]

    # Start menu for that module
    menu = Menu(base_path, db)
    menu.module_menu(lang, module_id)


def _warn_unproven(full_path, lang, base_path, grader, runner, display):
    """Name the exercises in the file that a matching output does not prove."""
    exercises = [
        e
        for e in ExerciseScanner(base_path).scan_language(lang)
        if (base_path / e.file_path).resolve() == full_path.resolve()
    ]
    unproven = [
        e.function_name
        for e in exercises
        if grader.is_untouched(e) or not grader.is_reached(e, runner)
    ]
    if unproven:
        display.warning(
            "The output matches, but it does not check: " + ", ".join(unproven)
        )


def _find_solution(file_path: Path, base_path: Path) -> Optional[Path]:
    """Find the solution file for an exercise."""
    relative = file_path.relative_to(base_path) if file_path.is_relative_to(base_path) else file_path

    # Convert PYTHON/04_Funciones/ejercicios.py to SOLUCIONES/PYTHON/04_Funciones/ejercicios_solucion.py
    parts = relative.parts
    if parts[0] in ("PYTHON", "RUST"):
        ext = file_path.suffix
        solution_name = file_path.stem + "_solucion" + ext
        solution_path = base_path / "SOLUCIONES" / parts[0] / parts[1] / solution_name
        return solution_path

    return None


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """
    GRIND - Learn Python and Rust by doing exercises.

    Run without arguments to start interactive mode.
    """
    if ctx.invoked_subcommand is None:
        interactive()


if __name__ == "__main__":
    app()
