"""Display utilities using Rich."""

from typing import Dict, List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn
from rich.syntax import Syntax
from rich.text import Text
from rich import box

from ..core.exercise import Exercise, Language, ExerciseStatus
from ..db.models import Stats


class Display:
    """Rich-based display utilities."""

    def __init__(self):
        self.console = Console()

    def clear(self):
        """Clear the console."""
        self.console.clear()

    def print(self, *args, **kwargs):
        """Print to console."""
        self.console.print(*args, **kwargs)

    def header(self, title: str, subtitle: Optional[str] = None):
        """Display a header."""
        content = f"[bold cyan]{title}[/bold cyan]"
        if subtitle:
            content += f"\n[dim]{subtitle}[/dim]"
        self.console.print(Panel(content, box=box.DOUBLE))

    def success(self, message: str):
        """Display a success message."""
        self.console.print(f"[bold green][OK][/bold green] {message}")

    def error(self, message: str):
        """Display an error message."""
        self.console.print(f"[bold red][ERROR][/bold red] {message}")

    def warning(self, message: str):
        """Display a warning message."""
        self.console.print(f"[bold yellow][WARN][/bold yellow] {message}")

    def info(self, message: str):
        """Display an info message."""
        self.console.print(f"[bold blue][INFO][/bold blue] {message}")

    def show_stats(self, stats: Stats, python_progress: Dict, rust_progress: Dict):
        """Display statistics panel."""
        # Create stats table
        table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        table.add_column("Stat", style="dim")
        table.add_column("Value", style="bold")

        table.add_row("Exercises Completed", f"{stats.completed_exercises}/{stats.total_exercises}")
        table.add_row("Total Points", str(stats.total_points))
        table.add_row("Current Streak", f"{stats.current_streak} days")
        table.add_row("Completion", f"{stats.completion_percentage:.1f}%")

        self.console.print(Panel(table, title="[bold]Statistics[/bold]", box=box.ROUNDED))

    def show_modules(self, language: Language, progress: Dict[str, Dict[str, int]]):
        """Display modules with progress."""
        lang_name = "Python" if language == Language.PYTHON else "Rust"

        table = Table(
            title=f"[bold]{lang_name} Modules[/bold]",
            box=box.ROUNDED,
            show_lines=True,
        )
        table.add_column("#", style="dim", width=3)
        table.add_column("Module", style="cyan")
        table.add_column("Progress", justify="center")
        table.add_column("Completed", justify="right")

        for module_id, data in sorted(progress.items()):
            total = data["total"]
            completed = data["completed"]
            percentage = (completed / total * 100) if total > 0 else 0

            # Create progress bar
            bar = self._progress_bar(percentage)

            table.add_row(
                module_id.split("_")[0],
                module_id.split("_", 1)[1] if "_" in module_id else module_id,
                bar,
                f"{completed}/{total}",
            )

        self.console.print(table)

    def _progress_bar(self, percentage: float, width: int = 10) -> str:
        """Create a text-based progress bar."""
        filled = int(width * percentage / 100)
        empty = width - filled

        if percentage >= 100:
            color = "green"
        elif percentage >= 50:
            color = "yellow"
        else:
            color = "red"

        bar = "#" * filled + "-" * empty
        return f"[{color}]{bar}[/{color}] {percentage:.0f}%"

    def show_exercise(self, exercise: Exercise, code: Optional[str] = None):
        """Display an exercise."""
        # Header
        lang = "Python" if exercise.language == Language.PYTHON else "Rust"
        self.console.print(Panel(
            f"[bold]{exercise.module_id}[/bold] > "
            f"[cyan]{exercise.file_name}[/cyan] > "
            f"[yellow]{exercise.function_name}[/yellow]",
            title=f"[bold blue]{lang} Exercise[/bold blue]",
            subtitle=f"[dim]Line {exercise.line_number} | {exercise.difficulty.value} | {exercise.points} pts[/dim]",
            box=box.ROUNDED,
        ))

        # Description
        if exercise.description:
            self.console.print(f"\n[dim]Description:[/dim] {exercise.description}\n")

        # Code preview if provided
        if code:
            syntax = Syntax(
                code,
                "python" if exercise.language == Language.PYTHON else "rust",
                theme="monokai",
                line_numbers=True,
                start_line=exercise.line_number,
            )
            self.console.print(syntax)

    def show_validation_result(self, success: bool, message: str, diff: Optional[str] = None):
        """Display validation result."""
        if success:
            self.console.print(Panel(
                f"[bold green]CORRECT![/bold green]\n{message}",
                box=box.ROUNDED,
                border_style="green",
            ))
        else:
            content = f"[bold red]INCORRECT[/bold red]\n{message}"
            if diff:
                content += f"\n\n[dim]Diff:[/dim]\n{diff}"
            self.console.print(Panel(
                content,
                box=box.ROUNDED,
                border_style="red",
            ))

    def show_commands(self, commands: List[tuple]):
        """Display available commands."""
        table = Table(show_header=False, box=box.SIMPLE, padding=(0, 1))
        table.add_column("Key", style="bold cyan", width=5)
        table.add_column("Action")

        for key, description in commands:
            table.add_row(f"[{key}]", description)

        self.console.print(table)

    def prompt(self, message: str = "Select") -> str:
        """Show a prompt and get input."""
        return self.console.input(f"[bold cyan]{message}:[/bold cyan] ")
