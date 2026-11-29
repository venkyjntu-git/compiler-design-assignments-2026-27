from parser_generator.api import analyze_text
from parser_generator.parsing_table import format_conflict, format_table, predict_sets
from helpers import TEXTBOOK


def test_textbook_grammar_is_ll1_with_expected_cells():
    a = analyze_text(TEXTBOOK)
    assert a.ok and not a.conflicts
    g, t = a.grammar, a.table
    prod = lambda nt, tok: str(g.productions[t[nt][tok][0]])
    assert prod("E", "id") == "E -> T Ep"
    assert prod("Ep", "'+'") == "Ep -> '+' T Ep"
    assert prod("Ep", "$") == "Ep -> ε"          # chosen through FOLLOW
    assert prod("Tp", "')'") == "Tp -> ε"
    assert "'*'" not in t["E"]                    # blank cell = syntax error


def test_first_first_conflict_detected():
    a = analyze_text("s : 'a' 'b' | 'a' 'c' ;")
    assert not a.ok
    c = a.conflicts[0]
    assert c.kind == "FIRST/FIRST" and c.nonterminal == "s" and c.terminal == "'a'"
    assert len(c.productions) == 2


def test_first_follow_conflict_detected():
    # classic dangling-else shape: 'e' can start the optional part or follow it
    a = analyze_text("s : 'i' s opt | 'x' ;\nopt : 'e' s | epsilon ;")
    kinds = {(c.nonterminal, c.kind) for c in a.conflicts}
    assert ("opt", "FIRST/FOLLOW") in kinds


def test_left_recursive_grammar_reports_conflict_and_error():
    a = analyze_text("e : e '+' t | t ;\nt : 'n' ;")
    assert a.conflicts and any(i.code == "LEFT_RECURSION" for i in a.issues)


def test_format_helpers():
    a = analyze_text("s : 'a' 'b' | 'a' 'c' ;")
    text = format_conflict(a.conflicts[0], a.grammar)
    assert "FIRST/FIRST" in text and "line 1" in text and "left-factor" in text
    ok = analyze_text(TEXTBOOK)
    assert "Ep -> ε" in format_table(ok.grammar, ok.table)
    assert predict_sets(ok.grammar, ok.table)[1] == {"'+'"}
    assert predict_sets(ok.grammar, ok.table)[2] == {"')'", "$"}
