"""Shared helpers for the test-suite."""
import importlib.util
import os

from parser_generator.api import analyze_file, analyze_text
from parser_generator.code_generator import write_parser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALC_GRAMMAR = os.path.join(ROOT, "grammars", "calculator.grammar")
JSON_GRAMMAR = os.path.join(ROOT, "grammars", "json.grammar")

# The textbook expression grammar (Dragon book 4.28) in our file format.
TEXTBOOK = """
%token id /[a-z]+/
%skip /[ ]+/
E  : T Ep ;
Ep : '+' T Ep | epsilon ;
T  : F Tp ;
Tp : '*' F Tp | epsilon ;
F  : '(' E ')' | id ;
"""


def generate_module(grammar_path, tmp_path, name):
    """Generate a parser from a grammar file into tmp_path and import it."""
    analysis = analyze_file(grammar_path)
    assert analysis.ok
    out = str(tmp_path / (name + ".py"))
    write_parser(analysis.grammar, analysis.table, out, os.path.basename(grammar_path))
    return load_module(out, name)


def generate_from_text(text, tmp_path, name="gen"):
    analysis = analyze_text(text)
    assert analysis.ok, analysis.issues
    out = str(tmp_path / (name + ".py"))
    write_parser(analysis.grammar, analysis.table, out, "<text>")
    return load_module(out, name)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
