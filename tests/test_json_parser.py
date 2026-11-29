import json  # used ONLY by the tests, as an independent oracle to compare against
import os
import subprocess
import sys

from helpers import JSON_GRAMMAR, ROOT, generate_module


def load(tmp_path):
    return generate_module(JSON_GRAMMAR, tmp_path, "json_parser_mod")


def test_scalars(tmp_path):
    mod = load(tmp_path)
    for text in ("42", "-3.5", "1e3", "2.5E-2", '"hi"', "true", "false", "null", "0"):
        assert mod.to_python(mod.parse(text)) == json.loads(text), text


def test_kinds_of_nodes(tmp_path):
    mod = load(tmp_path)
    assert mod.parse("true").kind == "Boolean" and mod.parse("null").kind == "Null"
    assert mod.parse("[]").kind == "Array" and mod.parse("{}").kind == "Object"
    assert mod.parse("3").value == 3 and isinstance(mod.parse("3").value, int)
    assert isinstance(mod.parse("3.0").value, float)


def test_objects_arrays_and_nesting(tmp_path):
    mod = load(tmp_path)
    samples = ['{"a": 1, "b": [true, null, {"c": "d"}]}', "[1, [2, [3, [4]]]]", '{"x": {"y": {"z": []}}}',
               '  [ {"k" : 1 } , { } , [ ] ]  ', '{"dup": 1, "dup": 2}']
    for text in samples:
        assert mod.to_python(mod.parse(text)) == json.loads(text), text


def test_string_escapes(tmp_path):
    mod = load(tmp_path)
    samples = [r'"a\nb\t\"q\" \\ \/"', r'"\u00e9\u4e2d"', r'"\ud83d\ude00"', '"é中"', r'"\b\f\r"']
    for text in samples:
        assert mod.to_python(mod.parse(text)) == json.loads(text), text


def test_example_file_matches_reference_parser(tmp_path):
    mod = load(tmp_path)
    text = open(os.path.join(ROOT, "examples", "json", "input.json"), encoding="utf-8").read()
    assert mod.to_python(mod.parse(text)) == json.loads(text)


def test_ast_structure_and_parent_links(tmp_path):
    mod = load(tmp_path)
    tree = mod.parse('{"a": [1, 2]}')
    member = tree.children[0]
    assert tree.kind == "Object" and member.kind == "Member"
    assert member.children[0].value == "a" and member.children[1].kind == "Array"
    assert member.parent is tree
    assert tree.to_dict()["children"][0]["children"][1]["children"][0] == {"type": "Number", "value": 1}


def test_large_array_does_not_overflow(tmp_path):
    mod = load(tmp_path)
    text = "[" + ",".join(str(i) for i in range(2000)) + "]"
    assert len(mod.parse(text).children) == 2000


def test_invalid_json_is_rejected_with_location(tmp_path):
    mod = load(tmp_path)
    cases = [('{"a": }', 1, 7), ("[1, 2,]", 1, 7), ('{"a" 1}', 1, 6), ("[1 2]", 1, 4), ('{"a": 1', 1, 8),
             ("{'a': 1}", 1, 2), ("[tru]", 1, 2), ("[01]", 1, 3), ('"open', 1, 1), ("", 1, 1),
             ("[1]\n]", 2, 1), ('{"a": 1,}', 1, 9), ("[1] 2", 1, 5), ("nul", 1, 1), ('"\\x"', 1, 1),
             ('{"a":\n  [1,\n   ]}', 3, 4)]
    for text, line, col in cases:
        try:
            mod.parse(text)
        except mod.ParseError as exc:
            assert (exc.line, exc.col) == (line, col), (text, exc)
        else:
            raise AssertionError("accepted invalid JSON %r" % text)


def test_error_message_is_meaningful(tmp_path):
    mod = load(tmp_path)
    try:
        mod.parse("[1 2]")
    except mod.ParseError as exc:
        assert "unexpected NUMBER '2'" in str(exc) and "']'" in str(exc) and "','" in str(exc)


def test_agrees_with_reference_on_accept_reject(tmp_path):
    mod = load(tmp_path)
    for text in ['{"a":1}', "[1,2", "[,]", '{"a":[1,{"b":null}]}', "{", "[1]]", '{"a":tru}', "-", "1.", ".5", "[1.5e]"]:
        try:
            json.loads(text)
            expected = True
        except ValueError:
            expected = False
        try:
            mod.parse(text)
            got = True
        except mod.ParseError:
            got = False
        assert got == expected, text


def test_example_outputs_match():
    script = os.path.join(ROOT, "examples", "generated", "json_parser.py")
    ok = subprocess.run([sys.executable, script, "-f", "examples/json/input.json"], capture_output=True,
                        text=True, encoding="utf-8", cwd=ROOT)
    assert ok.returncode == 0
    assert ok.stdout == open(os.path.join(ROOT, "examples/json/expected_output.txt"), encoding="utf-8").read()
    bad = subprocess.run([sys.executable, script, "--lines", "--no-tree", "-f", "examples/json/invalid_cases.txt"],
                         capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    assert bad.returncode == 1
    assert bad.stdout == open(os.path.join(ROOT, "examples/json/expected_invalid_output.txt"), encoding="utf-8").read()
