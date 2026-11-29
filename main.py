#!/usr/bin/env python3
"""Command-line interface of the Mini Parser Generator.

    python main.py validate grammars/calculator.grammar
    python main.py analyze  grammars/calculator.grammar
    python main.py table    grammars/calculator.grammar
    python main.py generate grammars/calculator.grammar [-o OUTPUT.py]

Exit codes: 0 success, 1 grammar problems / conflicts, 2 usage or file errors.
"""
import argparse
import os
import sys

from parser_generator.api import analyze_file
from parser_generator.code_generator import write_parser
from parser_generator.error_handler import GrammarError, format_issue
from parser_generator.first_follow import format_sets
from parser_generator.parsing_table import format_conflict, format_table


def _load(path):
    """Load + analyse; print diagnostics. Returns (analysis, ok)."""
    analysis = analyze_file(path)
    for issue in analysis.issues:
        print(format_issue(issue, path))
    for conflict in analysis.conflicts:
        print("error[LL1_CONFLICT]: " + path + ": " + format_conflict(conflict, analysis.grammar))
    return analysis


def cmd_validate(args):
    analysis = _load(args.grammar)
    errors = sum(i.severity == "error" for i in analysis.issues) + len(analysis.conflicts)
    warnings = sum(i.severity == "warning" for i in analysis.issues)
    if errors:
        print(f"\nINVALID: {errors} error(s), {warnings} warning(s)")
        return 1
    print(f"OK: {args.grammar} is a valid LL(1) grammar ({warnings} warning(s))")
    return 0


def cmd_analyze(args):
    analysis = _load(args.grammar)
    if analysis.first is None:
        print("\nCannot compute FIRST/FOLLOW: fix the errors above first.")
        return 1
    g = analysis.grammar
    print(f"Grammar '{g.name}', start symbol: {g.start}")
    print("\nProductions:")
    for p in g.productions:
        print(f"  [{p.index:>2}] {p}")
    print("\nNullable: " + (", ".join(sorted(analysis.nullable)) or "(none)"))
    print("\nFIRST sets:\n" + format_sets(analysis.first, g))
    print("\nFOLLOW sets:\n" + format_sets(analysis.follow, g))
    return 0


def cmd_table(args):
    analysis = _load(args.grammar)
    if analysis.table is None:
        return 1
    print("LL(1) parsing table (production number, lookahead set):")
    print(format_table(analysis.grammar, analysis.table))
    return 1 if analysis.conflicts else 0


def cmd_generate(args):
    analysis = _load(args.grammar)
    if not analysis.ok:
        print("\nNo parser generated: fix the errors/conflicts above.")
        return 1
    out = args.output or os.path.join("examples", "generated", analysis.grammar.name + "_parser.py")
    write_parser(analysis.grammar, analysis.table, out, source_name=os.path.basename(args.grammar))
    print(f"Generated {out}")
    return 0


def build_arg_parser():
    ap = argparse.ArgumentParser(prog="main.py", description="Mini Parser Generator (LL(1), Python output)")
    sub = ap.add_subparsers(dest="command", required=True)
    for name, func, text in (("validate", cmd_validate, "check a grammar"),
                             ("analyze", cmd_analyze, "show productions, FIRST and FOLLOW sets"),
                             ("table", cmd_table, "show the LL(1) parsing table"),
                             ("generate", cmd_generate, "generate a standalone parser")):
        p = sub.add_parser(name, help=text)
        p.add_argument("grammar", help="path to a .grammar file")
        if name == "generate":
            p.add_argument("-o", "--output", help="output file (default: examples/generated/<name>_parser.py)")
        p.set_defaults(func=func)
    return ap


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    try:
        return args.func(args)
    except GrammarError as exc:
        print(exc.format(args.grammar))
        return 1
    except OSError as exc:
        print(f"error: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
