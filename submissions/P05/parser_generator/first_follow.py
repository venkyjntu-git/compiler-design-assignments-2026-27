"""NULLABLE, FIRST and FOLLOW computation (classic fixed-point algorithms).

Conventions:  EPSILON ('ε') inside a FIRST set means "can derive the empty
string";  EOF ('$') is the end-of-input marker that is in FOLLOW(start).
"""
EPSILON = "ε"
EOF = "$"


def compute_nullable(grammar):
    """A nonterminal is nullable if some production has an all-nullable RHS.

    Repeat until nothing changes (fixed point). An empty RHS is trivially nullable.
    """
    nullable = set()
    changed = True
    while changed:
        changed = False
        for p in grammar.productions:
            if p.lhs not in nullable and all(s in nullable for s in p.rhs):
                nullable.add(p.lhs)
                changed = True
    return nullable


def first_of_sequence(seq, grammar, first):
    """FIRST of a string of symbols X1 X2 ... Xn.

    Add FIRST(X1)-{ε}; if X1 is nullable continue with X2, and so on.
    If every symbol is nullable the result also contains ε.
    """
    result = set()
    for sym in seq:
        if grammar.is_terminal(sym):
            result.add(sym)
            return result
        f = first.get(sym, set())
        result |= f - {EPSILON}
        if EPSILON not in f:
            return result
    result.add(EPSILON)
    return result


def compute_first(grammar, nullable=None):
    """FIRST(A) = terminals that can begin a string derived from A."""
    if nullable is None:
        nullable = compute_nullable(grammar)
    first = {nt: set() for nt in grammar.nonterminals}
    for nt in nullable:
        first[nt].add(EPSILON)
    changed = True
    while changed:
        changed = False
        for p in grammar.productions:
            before = len(first[p.lhs])
            first[p.lhs] |= first_of_sequence(p.rhs, grammar, first) - {EPSILON}
            if len(first[p.lhs]) != before:
                changed = True
    return first


def compute_follow(grammar, first):
    """FOLLOW(A) = terminals that can appear right after A in some sentential form.

    Rules: $ in FOLLOW(start). For  B -> α A β :  FOLLOW(A) ⊇ FIRST(β)-{ε},
    and if β is nullable (or empty) FOLLOW(A) ⊇ FOLLOW(B).
    """
    follow = {nt: set() for nt in grammar.nonterminals}
    if grammar.start in follow:
        follow[grammar.start].add(EOF)
    changed = True
    while changed:
        changed = False
        for p in grammar.productions:
            for i, sym in enumerate(p.rhs):
                if sym not in follow:
                    continue
                before = len(follow[sym])
                f = first_of_sequence(p.rhs[i + 1:], grammar, first)
                follow[sym] |= f - {EPSILON}
                if EPSILON in f:
                    follow[sym] |= follow[p.lhs]
                if len(follow[sym]) != before:
                    changed = True
    return follow


def format_sets(sets, grammar):
    """Pretty text for FIRST or FOLLOW dictionaries (stable order)."""
    lines = []
    for nt in grammar.nonterminals:
        items = sorted(sets[nt], key=lambda s: (s == EPSILON, s == EOF, s))
        lines.append(f"  {nt:<14} = {{ {', '.join(items)} }}")
    return "\n".join(lines)
