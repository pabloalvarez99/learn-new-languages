"""Validator that compares exercise output with expected output."""

from dataclasses import dataclass
from difflib import unified_diff
from typing import List, Optional


@dataclass
class ValidationResult:
    """Result of validating an exercise."""

    success: bool
    message: str = ""
    expected: str = ""
    actual: str = ""
    diff: Optional[str] = None

    @property
    def feedback(self) -> str:
        """Get user-friendly feedback message."""
        if self.success:
            return self.message or "Correct!"

        msg = self.message or "Output doesn't match expected"
        if self.diff:
            msg += f"\n\n{self.diff}"
        return msg


class OutputValidator:
    """Validates exercise output by comparing with expected output."""

    def validate(self, actual: str, expected: str) -> ValidationResult:
        """Compare actual output with expected output."""
        actual_normalized = self._normalize(actual)
        expected_normalized = self._normalize(expected)

        if actual_normalized == expected_normalized:
            return ValidationResult(
                success=True,
                message="Correct! Output matches expected.",
                expected=expected_normalized,
                actual=actual_normalized,
            )

        # Generate diff for feedback
        diff = self._generate_diff(expected_normalized, actual_normalized)

        return ValidationResult(
            success=False,
            message="Output doesn't match expected",
            expected=expected_normalized,
            actual=actual_normalized,
            diff=diff,
        )

    def _normalize(self, text: str) -> str:
        """Normalize text for comparison."""
        # Remove trailing whitespace from each line
        lines = [line.rstrip() for line in text.split("\n")]
        # Remove trailing empty lines
        while lines and not lines[-1]:
            lines.pop()
        # Remove leading empty lines
        while lines and not lines[0]:
            lines.pop(0)
        return "\n".join(lines)

    def _generate_diff(self, expected: str, actual: str) -> str:
        """Generate a unified diff between expected and actual."""
        expected_lines = expected.split("\n")
        actual_lines = actual.split("\n")

        diff_lines = list(unified_diff(
            expected_lines,
            actual_lines,
            fromfile="expected",
            tofile="actual",
            lineterm="",
        ))

        if not diff_lines:
            return ""

        # Limit diff to first 20 lines for readability
        if len(diff_lines) > 20:
            diff_lines = diff_lines[:20] + ["... (diff truncated)"]

        return "\n".join(diff_lines)

    def validate_contains(self, actual: str, expected_patterns: List[str]) -> ValidationResult:
        """Validate that output contains all expected patterns."""
        actual_normalized = self._normalize(actual)
        missing = []

        for pattern in expected_patterns:
            if pattern not in actual_normalized:
                missing.append(pattern)

        if not missing:
            return ValidationResult(
                success=True,
                message="Output contains all expected patterns.",
                actual=actual_normalized,
            )

        return ValidationResult(
            success=False,
            message=f"Missing in output: {missing}",
            actual=actual_normalized,
        )
