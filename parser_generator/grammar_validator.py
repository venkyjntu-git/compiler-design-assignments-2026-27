"""Grammar validation: finds problems before any code is generated.

Checks: no rules / missing start, undefined symbols, bad semantic actions,
unproductive nonterminals (error), unreachable nonterminals (warning),
unused tokens (warning) and left recursion (error - LL(1) cannot handle it).
LL(1) *conflicts* are found later by parsing_table.py.
"""
from .error_handler import Issue
from .first_follow import compute_nullable
from .grammar_loader import ACTION_REF

# Problems after which FIRST/FOLLOW/table construction makes no sense.
STRUCTURAL_CODES = {"NO_RULES", "NO_START", "UNDEFINED_SYMBOL"}


def check_undefined(g):
    issues = []
    if not g.productions:
        return [Issue("error", "NO_RULES", "the grammar contains no rules")]
    if g.start not in g.rule_lines:
        issues.append(Issue("error", "NO_START", f"start symbol '{g.start}' has no rule", g.start_line))
    seen = set()
    for p in g.productions:
        for sym, line in zip(p.rhs, p.rhs_lines):
            if g.is_terminal(sym) or g.is_nonterminal(sym) or (sym, line) in seen:
                continue
            seen.add((sym, line))
            hint = None
            if sym.isupper():
                hint = f"declare it with: %token {sym} /regex/"
            else:
                hint = f"define a rule '{sym} : ... ;' or fix the spelling"
            issues.append(Issue("error", "UNDEFINED_SYMBOL",
                                f"symbol '{sym}' used in rule '{p.lhs}' is neither a token nor a rule", line, hint))
    return issues


def check_actions(g):
    issues = []
    for p in g.productions:
        if not p.action:
            continue
        for m in ACTION_REF.finditer(p.action):
            n = int(m.group(1))
            if n < 1 or n > len(p.rhs):
                issues.append(Issue("error", "BAD_ACTION_REF",
                                    f"action of '{p}' uses ${n} but the production has {len(p.rhs)} symbol(s)", p.line,
                                    "$1 is the first symbol on the right-hand side"))
        try:
            compile(ACTION_REF.sub(lambda m: "_" + m.group(1), p.action), "<action>", "eval")
        except SyntaxError as exc:
            issues.append(Issue("error", "BAD_ACTION_SYNTAX",
                                f"action of '{p}' is not a valid Python expression ({exc.msg})", p.line))
    return issues


def productive_set(g):
    """Nonterminals that can derive at least one string of terminals."""
    productive = set()
    changed = True
    while changed:
        changed = False
        for p in g.productions:
            if p.lhs in productive:
                continue
            # undefined symbols are treated as terminals so they cause no extra noise
            if all(not g.is_nonterminal(s) or s in productive for s in p.rhs):
                productive.add(p.lhs)
                changed = True
    return productive


def reachable_set(g):
    """Nonterminals reachable from the start symbol (graph search)."""
    reachable, work = set(), [g.start]
    while work:
        nt = work.pop()
        if nt in reachable or not g.is_nonterminal(nt):
            continue
        reachable.add(nt)
        for p in g.productions_for(nt):
            work.extend(s for s in p.rhs if g.is_nonterminal(s))
    return reachable


def find_left_recursion(g, nullable):
    """Return nonterminals A with A =>+ A α (direct or indirect left recursion).

    Edge A -> B exists if A -> α B β and α is nullable; a cycle means left recursion.
    """
    edges = {nt: set() for nt in g.nonterminals}
    for p in g.productions:
        for sym in p.rhs:
            if g.is_nonterminal(sym):
                edges[p.lhs].add(sym)
            if sym not in nullable:
                break
    result = []
    for start in g.nonterminals:
        stack, seen = list(edges[start]), set()
        while stack:
            cur = stack.pop()
            if cur == start:
                result.append(start)
                break
            if cur not in seen:
                seen.add(cur)
                stack.extend(edges.get(cur, ()))
    return result


def validate_grammar(g):
    """Run every check; returns a list of Issue objects."""
    issues = check_undefined(g)
    if any(i.code in ("NO_RULES",) for i in issues):
        return issues
    issues += check_actions(g)

    productive = productive_set(g)
    for nt in g.nonterminals:
        if nt not in productive:
            issues.append(Issue("error", "UNPRODUCTIVE", f"nonterminal '{nt}' is unproductive: it can never derive a string of terminals",
                                g.rule_lines[nt], "every alternative contains a symbol that never terminates (infinite recursion?)"))
    if g.start in g.rule_lines:
        reachable = reachable_set(g)
        for nt in g.nonterminals:
            if nt not in reachable:
                issues.append(Issue("warning", "UNREACHABLE", f"nonterminal '{nt}' is unreachable from start symbol '{g.start}'",
                                    g.rule_lines[nt], "remove it or use it in another rule"))
    used = {s for p in g.productions for s in p.rhs}
    for name in g.tokens:
        if name not in used:
            issues.append(Issue("warning", "UNUSED_TOKEN", f"token '{name}' is declared but never used", g.token_lines[name]))
    nullable = compute_nullable(g)
    for nt in find_left_recursion(g, nullable):
        issues.append(Issue("error", "LEFT_RECURSION", f"nonterminal '{nt}' is left-recursive; an LL(1) parser would loop forever",
                            g.rule_lines[nt], "rewrite  A -> A x | y  as  A -> y A_tail ;  A_tail -> x A_tail | epsilon"))
    return issues
