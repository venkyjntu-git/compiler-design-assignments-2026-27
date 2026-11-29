"""One-call pipeline: load -> validate -> FIRST/FOLLOW -> LL(1) table."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .error_handler import Issue, has_errors
from .first_follow import compute_first, compute_follow, compute_nullable
from .grammar_loader import Grammar, load_grammar, parse_grammar
from .grammar_validator import STRUCTURAL_CODES, validate_grammar
from .parsing_table import Conflict, build_ll1_table


@dataclass
class Analysis:
    grammar: Grammar
    issues: List[Issue]
    nullable: Optional[set] = None
    first: Optional[Dict] = None
    follow: Optional[Dict] = None
    table: Optional[Dict] = None
    conflicts: List[Conflict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when the grammar has no errors and is LL(1)."""
        return not has_errors(self.issues) and not self.conflicts


def analyze_grammar(grammar: Grammar) -> Analysis:
    issues = validate_grammar(grammar)
    result = Analysis(grammar, issues)
    if any(i.code in STRUCTURAL_CODES for i in issues):
        return result
    result.nullable = compute_nullable(grammar)
    result.first = compute_first(grammar, result.nullable)
    result.follow = compute_follow(grammar, result.first)
    result.table, result.conflicts = build_ll1_table(grammar, result.first, result.follow)
    return result


def analyze_text(text: str) -> Analysis:
    return analyze_grammar(parse_grammar(text))


def analyze_file(path: str) -> Analysis:
    return analyze_grammar(load_grammar(path))
