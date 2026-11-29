"""Error and diagnostic types shared by all generator modules.

Two kinds of problems exist:
  * GrammarError - the grammar file cannot even be read (bad syntax). Fatal.
  * Issue        - a semantic problem found by the validator (undefined symbol,
                   unreachable rule ...). An Issue is an 'error' or a 'warning'.
"""
from dataclasses import dataclass
from typing import Optional, List


class GrammarError(Exception):
    """Raised when the grammar file is syntactically invalid."""

    def __init__(self, message: str, line: Optional[int] = None, hint: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.line = line
        self.hint = hint

    def format(self, filename: Optional[str] = None) -> str:
        where = ""
        if filename and self.line:
            where = f"{filename}:{self.line}: "
        elif filename:
            where = f"{filename}: "
        elif self.line:
            where = f"line {self.line}: "
        text = f"error: {where}{self.message}"
        if self.hint:
            text += f"\n  hint: {self.hint}"
        return text


@dataclass
class Issue:
    """One diagnostic produced by the grammar validator."""
    severity: str            # 'error' or 'warning'
    code: str                # short machine-readable id, e.g. 'UNDEFINED_SYMBOL'
    message: str
    line: Optional[int] = None
    hint: Optional[str] = None


def format_issue(issue: Issue, filename: Optional[str] = None) -> str:
    loc = ""
    if filename and issue.line:
        loc = f"{filename}:{issue.line}: "
    elif issue.line:
        loc = f"line {issue.line}: "
    text = f"{issue.severity}[{issue.code}]: {loc}{issue.message}"
    if issue.hint:
        text += f"\n  hint: {issue.hint}"
    return text


def has_errors(issues: List[Issue]) -> bool:
    return any(i.severity == "error" for i in issues)
