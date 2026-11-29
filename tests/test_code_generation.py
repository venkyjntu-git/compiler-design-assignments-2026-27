import os
import subprocess
import sys

import main as cli
from parser_generator.api import analyze_file, analyze_text
from parser_generator.code_generator import generate_parser_source
from helpers import CALC_GRAMMAR, JSON_GRAMMAR, ROOT, TEXTBOOK, generate_from_text, generate_module


def source_of(path):
    a = analyze_file(path)
    return generate_parser_source(a.grammar, a.table, os.path.basename(path))


def test_generated_source_is_valid_python_and_standalone():
    for path in (CALC_GRAMMAR, JSON_GRAMMAR):
        src = source_of(path)
        compile(src, "<generated>", "exec")
        assert "parser_generator" not in src          # no dependency on the generator
        assert "class Parser" in src and "def tokenize" in src


def test_one_method_per_nonterminal():
    a = analyze_file(CALC_GRAMMAR)
    src = source_of(CALC_GRAMMAR)
    for nt in a.grammar.nonterminals:
        assert f"def parse_{nt}(self)" in src


def test_committed_generated_files_are_up_to_date():
    for path, name in ((CALC_GRAMMAR, "calculator_parser.py"), (JSON_GRAMMAR, "json_parser.py")):
        committed = open(os.path.join(ROOT, "examples", "generated", name), encoding="utf-8").read()
        assert committed == source_of(path)


def test_default_ast_is_built_without_actions(tmp_path):
    mod = generate_from_text(TEXTBOOK, tmp_path)
    tree = mod.parse("a + b * c")
    assert tree.kind == "E"
    assert [c.kind for c in tree.children] == ["T", "Ep"]
    leaves = [n.value for n in tree.walk() if n.is_leaf() and n.value]
    assert leaves == ["a", "+", "b", "*", "c"]
    assert all(c.parent is tree for c in tree.children)      # parent links


def test_custom_action_and_hook(tmp_path):
    text = "%token N /[0-9]+/\n%code\ndef post_process(v):\n    return 'v=%s' % v\n%endcode\ns : N { int($1) * 2 } ;"
    mod = generate_from_text(text, tmp_path)
    assert mod.parse("21") == 42


def test_syntax_error_message_lists_expected_tokens(tmp_path):
    mod = generate_from_text(TEXTBOOK, tmp_path)
    try:
        mod.parse("a + + b")
    except mod.ParseError as exc:
        assert exc.line == 1 and exc.col == 5
        assert "unexpected '+'" in str(exc) and "'('" in str(exc) and "id" in str(exc)
        assert "^" in exc.format("a + + b")
    else:
        raise AssertionError("expected a ParseError")


def test_generated_parser_runs_as_script_outside_project(tmp_path):
    """Run the committed parser with a clean environment: proves independence."""
    script = os.path.join(ROOT, "examples", "generated", "calculator_parser.py")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    done = subprocess.run([sys.executable, script, "-e", "1+1"], cwd=str(tmp_path), env=env,
                          capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0 and "Result: 2" in done.stdout


def test_cli_generate_validate_analyze_table(tmp_path, capsys):
    out = str(tmp_path / "calc.py")
    assert cli.main(["generate", CALC_GRAMMAR, "-o", out]) == 0
    assert os.path.exists(out)
    assert cli.main(["validate", CALC_GRAMMAR]) == 0
    assert cli.main(["analyze", CALC_GRAMMAR]) == 0
    assert "FIRST sets" in capsys.readouterr().out
    assert cli.main(["table", CALC_GRAMMAR]) == 0


def test_cli_refuses_bad_grammars(tmp_path, capsys):
    bad = tmp_path / "bad.grammar"
    bad.write_text("s : 'a' 'b' | 'a' 'c' ;\n")
    out = str(tmp_path / "bad.py")
    assert cli.main(["generate", str(bad), "-o", out]) == 1
    assert not os.path.exists(out)                    # nothing generated
    assert "LL1_CONFLICT" in capsys.readouterr().out
    assert cli.main(["validate", str(bad)]) == 1
    undefined = tmp_path / "undef.grammar"
    undefined.write_text("s : missing ;\n")
    assert cli.main(["validate", str(undefined)]) == 1
    assert cli.main(["analyze", str(undefined)]) == 1
    broken = tmp_path / "broken.grammar"
    broken.write_text("s : 'a'\n")
    assert cli.main(["validate", str(broken)]) == 1
    assert cli.main(["validate", str(tmp_path / "missing.grammar")]) == 2
