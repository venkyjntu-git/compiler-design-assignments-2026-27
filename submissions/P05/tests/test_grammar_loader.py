import pytest

from parser_generator.error_handler import GrammarError
from parser_generator.grammar_loader import load_grammar, parse_grammar
from helpers import CALC_GRAMMAR, JSON_GRAMMAR, TEXTBOOK


def test_loads_tokens_rules_and_start():
    g = parse_grammar(TEXTBOOK)
    assert g.start == "E"
    assert g.nonterminals == ["E", "Ep", "T", "Tp", "F"]
    assert "id" in g.tokens
    assert set(g.literals) == {"'+'", "'*'", "'('", "')'"}
    assert len(g.productions) == 8


def test_epsilon_forms_are_empty_productions():
    g = parse_grammar("a : 'x' | epsilon | ε | ;")
    assert [p.rhs for p in g.productions] == [["'x'"], [], [], []]


def test_action_is_captured_with_nested_braces_and_strings():
    g = parse_grammar("a : 'x' { {'k': '}'} } ;")
    assert g.productions[0].action == "{'k': '}'}"


def test_directives_and_code_block():
    g = parse_grammar("%name demo\n%skip /[ ]+/\n%start b\n%code\nX = 1\n%endcode\na : 'x' ;\nb : a ;\n")
    assert g.name == "demo" and g.start == "b" and g.skip == ["[ ]+"]
    assert g.code == "X = 1"


def test_default_start_is_first_rule():
    assert parse_grammar("p : 'x' ; q : 'y' ;").start == "p"


def test_comments_are_ignored():
    g = parse_grammar("# line comment\na : /* block */ 'x' ; # trailing\n")
    assert len(g.productions) == 1


def test_line_numbers_are_tracked():
    g = parse_grammar("%token N /[0-9]+/\n\na : N\n  | 'x' ;\n")
    assert g.productions[0].line == 3 and g.productions[1].line == 4


def test_real_grammar_files_load():
    assert load_grammar(CALC_GRAMMAR).name == "calculator"
    assert load_grammar(JSON_GRAMMAR).name == "json"


def _error(text):
    with pytest.raises(GrammarError) as info:
        parse_grammar(text)
    return info.value


def test_missing_semicolon_reports_line():
    err = _error("a : 'x'\nb : 'y' ;")
    assert err.line == 2 and "expected" in err.message


def test_duplicate_rule_is_error():
    assert "defined twice" in _error("a : 'x' ;\na : 'y' ;").message


def test_duplicate_token_is_error():
    assert "twice" in _error("%token N /a/\n%token N /b/\na : N ;").message


def test_bad_regex_is_error():
    assert "invalid regular expression" in _error("%token N /[/\na : N ;").message


def test_empty_matching_regex_is_error():
    assert "empty string" in _error("%token N /a*/\na : N ;").message


def test_unknown_directive_is_error():
    assert "unknown directive" in _error("%bogus x\na : 'x' ;").message


def test_unclosed_code_block_and_action_and_string():
    assert "never closed" in _error("%code\nx=1\na : 'x' ;").message
    assert "never closed" in _error("a : 'x' { foo ;").message
    assert "unterminated" in _error("a : 'x ;").message


def test_epsilon_mixed_with_symbols_is_error():
    assert "epsilon" in _error("a : 'x' epsilon ;").message


def test_token_and_rule_name_clash():
    assert "both" in _error("%token a /x/\na : 'y' ;").message


def test_unexpected_character():
    assert "unexpected character" in _error("a : 'x' @ ;").message
