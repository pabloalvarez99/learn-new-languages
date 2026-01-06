"""Scanner for finding exercises with TODOs in Python and Rust files."""

import ast
import re
from pathlib import Path
from typing import List, Iterator, Tuple

from .exercise import Exercise, Language, Difficulty


class ExerciseScanner:
    """Scans Python and Rust files for exercises (functions with TODOs)."""

    def __init__(self, base_path: Path):
        self.base_path = base_path

    def scan_all(self) -> List[Exercise]:
        """Scan all Python and Rust exercise files."""
        exercises = []
        exercises.extend(self.scan_language(Language.PYTHON))
        exercises.extend(self.scan_language(Language.RUST))
        return exercises

    def scan_language(self, language: Language) -> List[Exercise]:
        """Scan all exercises for a specific language."""
        exercises = []
        lang_folder = "PYTHON" if language == Language.PYTHON else "RUST"
        lang_path = self.base_path / lang_folder

        if not lang_path.exists():
            return exercises

        # Find all module directories
        for module_path in sorted(lang_path.iterdir()):
            if module_path.is_dir() and module_path.name[0].isdigit():
                exercises.extend(self._scan_module(module_path, language))

        return exercises

    def _scan_module(self, module_path: Path, language: Language) -> List[Exercise]:
        """Scan all exercise files in a module."""
        exercises = []
        module_id = module_path.name

        # Find exercise files
        pattern = "*.py" if language == Language.PYTHON else "*.rs"
        for file_path in sorted(module_path.glob(pattern)):
            # Skip solution files
            if "_solucion" in file_path.name:
                continue
            # Skip __init__.py and similar
            if file_path.name.startswith("_"):
                continue

            file_exercises = self._scan_file(file_path, language, module_id)
            exercises.extend(file_exercises)

        return exercises

    def _scan_file(
        self,
        file_path: Path,
        language: Language,
        module_id: str
    ) -> List[Exercise]:
        """Scan a single file for exercises."""
        if language == Language.PYTHON:
            return self._scan_python_file(file_path, module_id)
        else:
            return self._scan_rust_file(file_path, module_id)

    def _scan_python_file(self, file_path: Path, module_id: str) -> List[Exercise]:
        """Extract functions with TODO from a Python file using AST."""
        exercises = []

        try:
            source = file_path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (SyntaxError, UnicodeDecodeError):
            return exercises

        source_lines = source.split("\n")

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Get function body lines
                start_line = node.lineno - 1
                end_line = node.end_lineno if hasattr(node, "end_lineno") else start_line + 10
                body_lines = source_lines[start_line:end_line]
                body = "\n".join(body_lines)

                # Check if has TODO
                if "# TODO" in body or "#TODO" in body:
                    docstring = ast.get_docstring(node) or ""
                    difficulty = Difficulty.from_filename(file_path.name)

                    exercise = Exercise(
                        id=Exercise.create_id(
                            Language.PYTHON,
                            module_id,
                            file_path.name,
                            node.name
                        ),
                        language=Language.PYTHON,
                        module_id=module_id,
                        file_name=file_path.name,
                        function_name=node.name,
                        difficulty=difficulty,
                        description=docstring.split("\n")[0] if docstring else "",
                        line_number=node.lineno,
                    )
                    exercises.append(exercise)

        return exercises

    def _scan_rust_file(self, file_path: Path, module_id: str) -> List[Exercise]:
        """Extract functions with TODO from a Rust file using regex."""
        exercises = []

        try:
            source = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return exercises

        # Regex to match Rust function definitions
        # Handles: fn name(...) { ... } and fn name(...) -> Type { ... }
        fn_pattern = r"fn\s+(\w+)\s*\([^)]*\)(?:\s*->\s*[^{]+)?\s*\{"

        # Find all functions
        for match in re.finditer(fn_pattern, source):
            fn_name = match.group(1)
            fn_start = match.start()

            # Find the matching closing brace
            brace_count = 1
            fn_end = match.end()
            while fn_end < len(source) and brace_count > 0:
                if source[fn_end] == "{":
                    brace_count += 1
                elif source[fn_end] == "}":
                    brace_count -= 1
                fn_end += 1

            fn_body = source[match.end():fn_end]

            # Check for TODO comments
            if "// TODO" in fn_body or "//TODO" in fn_body:
                # Get line number
                line_number = source[:fn_start].count("\n") + 1

                # Try to extract doc comment
                description = self._extract_rust_doc(source, fn_start)
                difficulty = Difficulty.from_filename(file_path.name)

                exercise = Exercise(
                    id=Exercise.create_id(
                        Language.RUST,
                        module_id,
                        file_path.name,
                        fn_name
                    ),
                    language=Language.RUST,
                    module_id=module_id,
                    file_name=file_path.name,
                    function_name=fn_name,
                    difficulty=difficulty,
                    description=description,
                    line_number=line_number,
                )
                exercises.append(exercise)

        return exercises

    def _extract_rust_doc(self, source: str, fn_start: int) -> str:
        """Extract doc comment (///) before a Rust function."""
        lines_before = source[:fn_start].rstrip().split("\n")

        doc_lines = []
        for line in reversed(lines_before):
            stripped = line.strip()
            if stripped.startswith("///"):
                doc_lines.insert(0, stripped[3:].strip())
            elif stripped.startswith("//"):
                continue  # Skip regular comments
            elif stripped == "":
                continue  # Skip empty lines
            else:
                break

        return " ".join(doc_lines)

    def count_todos(self) -> Tuple[int, int]:
        """Count total TODOs for Python and Rust."""
        python_count = len(self.scan_language(Language.PYTHON))
        rust_count = len(self.scan_language(Language.RUST))
        return python_count, rust_count
