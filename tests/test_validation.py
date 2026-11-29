from parser_generator.api import analyze_text
from parser_generator.grammar_loader import parse_grammar
from parser_generator.grammar_validator import validate_grammar, find_left_recursion
from parser_generator.first_follow import compute_nullable
from parser_generator.error_handler import format_issue, has_errors


def codes(text):
    return [i.code for i in validate_grammar(parse_grammar(text))]


def test_valid_grammar_has_no_issues():
    assert codes("%token N /[0-9]+/\ne : N ;") == []


def test_undefined_nonterminal_with_line():
    issues = validate_grammar(parse_grammar("a : b ;\n"))
    assert issues[0].code == "UNDEFINED_SYMBOL" and issues[0].line == 1
    assert "'b'" in issues[0].message


def test_undefined_token_gets_declaration_hint():
    issue = validate_grammar(parse_grammar("a : NUM ;"))[0]
    assert "%token NUM" in issue.hint


def test_unreachable_nonterminal_is_warning():
    issues = validate_grammar(parse_grammar("a : 'x' ;\nb : 'y' ;"))
    unreachable = [i for i in issues if i.code == "UNREACHABLE"]
    assert unreachable and unreachable[0].severity == "warning" and unreachable[0].line == 2


def test_unproductive_nonterminal_is_error():
    issues = validate_grammar(parse_grammar("s : 'x' | a ;\na : a 'y' ;"))
    bad = [i for i in issues if i.code == "UNPRODUCTIVE"]
    assert [i.line for i in bad] == [2]
    assert has_errors(issues)


def test_unused_token_is_warning():
    issues = validate_grammar(parse_grammar("%token N /[0-9]+/\na : 'x' ;"))
    assert [i.code for i in issues] == ["UNUSED_TOKEN"]


def test_direct_left_recursion():
    assert "LEFT_RECURSION" in codes("e : e '+' t | t ;\nt : 'n' ;")


def test_indirect_and_nullable_prefix_left_recursion():
    g = parse_grammar("a : b 'x' | 'y' ;\nb : a 'z' ;")
    assert set(find_left_recursion(g, compute_nullable(g))) == {"a", "b"}
    g2 = parse_grammar("a : n a 'x' | 'y' ;\nn : epsilon ;")
    assert find_left_recursion(g2, compute_nullable(g2)) == ["a"]


def test_bad_action_reference_and_syntax():
    assert "BAD_ACTION_REF" in codes("a : 'x' { $2 } ;")
    assert "BAD_ACTION_REF" in codes("a : 'x' { $0 } ;")
    assert "BAD_ACTION_SYNTAX" in codes("a : 'x' { 1 + } ;")


def test_missing_start_symbol():
    assert "NO_START" in codes("%start zzz\na : 'x' ;")


def test_empty_grammar():
    assert codes("%token N /[0-9]+/") == ["NO_RULES"]


def test_structural_errors_skip_analysis():
    result = analyze_text("a : b ;")
    assert result.first is None and not result.ok


def test_issue_formatting_contains_location_and_code():
    issue = validate_grammar(parse_grammar("a : b ;"))[0]
    text = format_issue(issue, "x.grammar")
    assert "x.grammar:1" in text and "UNDEFINED_SYMBOL" in text and "hint" in text
