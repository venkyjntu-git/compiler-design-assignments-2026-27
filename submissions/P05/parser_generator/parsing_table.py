"""LL(1) parsing-table construction and conflict detection.

Rule: for every production  A -> α
    * for each terminal a in FIRST(α)       put  A -> α  in table[A][a]
    * if ε is in FIRST(α), for each b in FOLLOW(A) put  A -> α in table[A][b]
If a cell receives two different productions the grammar is not LL(1).
"""
from dataclasses import dataclass
from typing import List

from .first_follow import EPSILON, first_of_sequence


@dataclass
class Conflict:
    nonterminal: str
    terminal: str
    productions: List[int]      # production indices that compete for the cell
    kind: str                   # 'FIRST/FIRST' or 'FIRST/FOLLOW'


def build_ll1_table(grammar, first, follow):
    """Return (table, conflicts); table[A][a] = [production indices]."""
    table = {nt: {} for nt in grammar.nonterminals}
    for p in grammar.productions:
        f = first_of_sequence(p.rhs, grammar, first)
        lookahead = set(f) - {EPSILON}
        if EPSILON in f:
            lookahead |= follow[p.lhs]
        for a in lookahead:
            cell = table[p.lhs].setdefault(a, [])
            if p.index not in cell:
                cell.append(p.index)

    conflicts = []
    for nt in grammar.nonterminals:
        for a in sorted(table[nt]):
            cell = table[nt][a]
            if len(cell) > 1:
                in_first = [i for i in cell
                            if a in first_of_sequence(grammar.productions[i].rhs, grammar, first)]
                kind = "FIRST/FIRST" if len(in_first) > 1 else "FIRST/FOLLOW"
                conflicts.append(Conflict(nt, a, list(cell), kind))
    return table, conflicts


def predict_sets(grammar, table):
    """Invert the table: production index -> set of lookahead terminals."""
    predict = {p.index: set() for p in grammar.productions}
    for nt, row in table.items():
        for a, cell in row.items():
            for idx in cell:
                predict[idx].add(a)
    return predict


def format_conflict(c, grammar):
    parts = [f"[{i}] {grammar.productions[i]} (line {grammar.productions[i].line})" for i in c.productions]
    text = (f"LL(1) conflict ({c.kind}) in '{c.nonterminal}' on lookahead {c.terminal}: "
            f"{len(parts)} productions apply: " + "; ".join(parts))
    if c.kind == "FIRST/FIRST":
        text += "\n  hint: left-factor the common prefix, or remove left recursion"
    else:
        text += "\n  hint: an empty alternative overlaps with FOLLOW; the grammar is ambiguous here (e.g. dangling else)"
    return text


def format_table(grammar, table):
    """Readable listing: one line per production with its lookahead set."""
    predict = predict_sets(grammar, table)
    lines = []
    for nt in grammar.nonterminals:
        for p in grammar.productions_for(nt):
            la = ", ".join(sorted(predict[p.index]))
            lines.append(f"  [{p.index:>2}] {str(p):<46} on {{ {la} }}")
    return "\n".join(lines)
