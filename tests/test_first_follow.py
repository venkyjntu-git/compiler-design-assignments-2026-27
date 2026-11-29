from parser_generator.first_follow import (EOF, EPSILON, compute_first, compute_follow,
                                           compute_nullable, first_of_sequence, format_sets)
from parser_generator.grammar_loader import parse_grammar
from helpers import TEXTBOOK


def sets():
    g = parse_grammar(TEXTBOOK)
    nullable = compute_nullable(g)
    first = compute_first(g, nullable)
    return g, nullable, first, compute_follow(g, first)


def test_nullable():
    _, nullable, _, _ = sets()
    assert nullable == {"Ep", "Tp"}


def test_first_sets_match_textbook():
    _, _, first, _ = sets()
    assert first["E"] == {"'('", "id"}
    assert first["T"] == {"'('", "id"}
    assert first["F"] == {"'('", "id"}
    assert first["Ep"] == {"'+'", EPSILON}
    assert first["Tp"] == {"'*'", EPSILON}


def test_follow_sets_match_textbook():
    _, _, _, follow = sets()
    assert follow["E"] == {"')'", EOF}
    assert follow["Ep"] == {"')'", EOF}
    assert follow["T"] == {"'+'", "')'", EOF}
    assert follow["Tp"] == {"'+'", "')'", EOF}
    assert follow["F"] == {"'*'", "'+'", "')'", EOF}


def test_first_of_sequence_handles_nullable_prefix():
    g, _, first, _ = sets()
    assert first_of_sequence(["Ep", "'*'"], g, first) == {"'+'", "'*'"}
    assert first_of_sequence(["Ep", "Tp"], g, first) == {"'+'", "'*'", EPSILON}
    assert first_of_sequence([], g, first) == {EPSILON}


def test_chain_of_nullables_and_follow_propagation():
    g = parse_grammar("s : a b 'z' ;\na : 'x' | epsilon ;\nb : 'y' | epsilon ;")
    first = compute_first(g)
    follow = compute_follow(g, first)
    assert first["s"] == {"'x'", "'y'", "'z'"}
    assert follow["a"] == {"'y'", "'z'"}


def test_format_sets_is_readable():
    g, _, first, _ = sets()
    assert "E" in format_sets(first, g) and EPSILON in format_sets(first, g)
