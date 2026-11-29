import os
import subprocess
import sys

from helpers import CALC_GRAMMAR, ROOT, generate_module


def load(tmp_path):
    return generate_module(CALC_GRAMMAR, tmp_path, "calc_parser")


def value(mod, text):
    return mod.evaluate_node(mod.parse(text))


def test_required_expressions(tmp_path):
    mod = load(tmp_path)
    assert value(mod, "2 + 3") == 5
    assert value(mod, "2 + 3 * 4") == 14
    assert value(mod, "(2 + 3) * 4") == 20
    assert value(mod, "10 / 2 - 3") == 2
    assert value(mod, "5 + (3 * 2)") == 11


def test_decimals_and_integers(tmp_path):
    mod = load(tmp_path)
    assert value(mod, "1.5 + 2.25") == 3.75
    assert isinstance(value(mod, "7"), int)
    assert value(mod, "7 / 2") == 3.5


def test_left_associativity(tmp_path):
    mod = load(tmp_path)
    assert value(mod, "10 - 4 - 3") == 3          # (10-4)-3, not 10-(4-3)
    assert value(mod, "100 / 10 / 5") == 2        # (100/10)/5
    tree = mod.parse("1 - 2 - 3")
    assert tree.value == "-" and tree.children[0].value == "-"


def test_right_associativity_of_power(tmp_path):
    mod = load(tmp_path)
    assert value(mod, "2 ^ 3 ^ 2") == 512         # 2^(3^2), not (2^3)^2 = 64
    tree = mod.parse("2 ^ 3 ^ 2")
    assert tree.children[1].kind == "BinOp"


def test_precedence_and_unary_minus(tmp_path):
    mod = load(tmp_path)
    assert value(mod, "-2 ^ 2") == -4
    assert value(mod, "2 * -3") == -6
    assert value(mod, "--4") == 4
    assert value(mod, "2 + 3 * 4 ^ 2 - 1") == 49
    assert value(mod, "((((1))))") == 1


def test_ast_shape_and_json(tmp_path):
    mod = load(tmp_path)
    tree = mod.parse("2 + 3 * 4")
    assert tree.kind == "BinOp" and tree.value == "+"
    assert [c.kind for c in tree.children] == ["Number", "BinOp"]
    assert tree.children[1].parent is tree
    data = tree.to_dict()
    assert data["children"][1]["value"] == "*"
    assert '"type": "BinOp"' in tree.to_json()
    assert "├──" in tree.pretty()
    assert tree.to_dot().startswith("digraph AST")
    assert len(list(tree.walk())) == 5


def test_syntax_errors_have_positions(tmp_path):
    mod = load(tmp_path)
    cases = {"2 +": (1, 4, "end of input"), "2 + * 3": (1, 5, "'*'"), "(2 + 3": (1, 7, "')'"),
             "2 3": (1, 3, "NUMBER '3'"), ")": (1, 1, "')'"), "": (1, 1, "end of input"),
             "2 +\n* 3": (2, 1, "'*'")}
    for text, (line, col, fragment) in cases.items():
        try:
            mod.parse(text)
        except mod.ParseError as exc:
            assert (exc.line, exc.col) == (line, col), text
            assert fragment in str(exc), text
        else:
            raise AssertionError("no error for %r" % text)


def test_lexical_error(tmp_path):
    mod = load(tmp_path)
    try:
        mod.parse("4 $ 4")
    except mod.ParseError as exc:
        assert exc.kind == "Lexical" and exc.col == 3
    else:
        raise AssertionError


def test_evaluation_errors(tmp_path):
    mod = load(tmp_path)
    for text in ("10 / 0", "0 ^ -1", "(-8) ^ 0.5"):
        try:
            value(mod, text)
        except mod.EvaluationError:
            pass
        else:
            raise AssertionError(text)


def test_post_process_hook_formats_result(tmp_path):
    mod = load(tmp_path)
    assert mod.post_process(mod.parse("10 / 2")) == "Result: 5"


def run_example(script, *args):
    done = subprocess.run([sys.executable, os.path.join(ROOT, "examples", "generated", script), *args],
                          capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    return done


def test_example_output_files_match():
    valid = run_example("calculator_parser.py", "--lines", "-f", "examples/calculator/input1.txt")
    assert valid.returncode == 0
    assert valid.stdout == open(os.path.join(ROOT, "examples/calculator/expected_output1.txt"), encoding="utf-8").read()

    valid = run_example("calculator_parser.py", "--lines", "-f", "examples/calculator/input2.txt")
    assert valid.returncode == 0
    assert valid.stdout == open(os.path.join(ROOT, "examples/calculator/expected_output2.txt"), encoding="utf-8").read()
    invalid = run_example("calculator_parser.py", "--lines", "-f", "examples/calculator/invalid_input1.txt")
    assert invalid.returncode == 1
    assert invalid.stdout == open(os.path.join(ROOT, "examples/calculator/expected_invalid_output1.txt"), encoding="utf-8").read()
    invalid = run_example("calculator_parser.py", "--lines", "-f", "examples/calculator/invalid_input2.txt")
    assert invalid.returncode == 1
    assert invalid.stdout == open(os.path.join(ROOT, "examples/calculator/expected_invalid_output2.txt"), encoding="utf-8").read()
    
    


def test_generated_cli_json_option():
    done = run_example("calculator_parser.py", "-e", "2*3", "--json", "--no-tree")
    assert '"type": "BinOp"' in done.stdout and "Result: 6" in done.stdout
