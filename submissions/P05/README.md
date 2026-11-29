# Mini Parser Generator

A small Yacc/ANTLR-style tool: it reads an annotated grammar file, checks it, builds an LL(1) table and writes a standalone Python recursive-descent parser that builds an AST.

## Team

- P.Siva Jyothi ,Roll Number: 24VV1A0546
- A.Ruthika , Roll Number: 24VV1A0504 
- CH.Naga Venkata Bhavya ,Roll Number :24VV1A0512

- Problem: P05 - Mini Parser Generator (Grammar to Parser Source Code), Track A
- Course: Compiler Design, 2026-27

## Problem statement

A parser is normally written by hand, which is slow and error-prone when the language changes. A parser generator removes that work: the programmer writes only a grammar, and the generator produces the parser source code. This project builds such a generator for LL(1) grammars. Given a grammar file with tokens, rules and semantic actions, it validates the grammar, computes FIRST/FOLLOW sets and the LL(1) table, reports conflicts and emits a standalone Python parser that builds an AST. It is demonstrated on a calculator language and on JSON.

## Background theory

**Parser generator.** A parser turns a token stream into a tree. A *parser generator* is itself a compiler: its input language is a grammar and its output is parser source code (see `docs/concepts.md` for the full beginner explanation of every term).

**LL(1).** The parser reads input **L**eft to right, builds a **L**eftmost derivation, and uses **1** token of lookahead to choose a production. That is possible when, for each nonterminal, the lookahead tokens of its alternatives never overlap.

* `FIRST(α)`: terminals that can start a string derived from α (ε if α can vanish).
* `FOLLOW(A)`: terminals that can appear right after A.
* Table rule: for `A -> α`, put it in `table[A][a]` for each `a` in `FIRST(α)`; if ε is in `FIRST(α)` also for each `a` in `FOLLOW(A)`. Two productions in one cell = LL(1) conflict.

**Worked example** (all output below is real output of this tool; the full walk-through is in `docs/concepts.md`):

```
expr : NUM tail ;
tail : '+' NUM tail | epsilon ;
```
```
FIRST(expr) = { NUM }      FOLLOW(expr) = { $ }
FIRST(tail) = { '+', ε }   FOLLOW(tail) = { $ }

[0] expr -> NUM tail       on { NUM }
[1] tail -> '+' NUM tail   on { '+' }
[2] tail -> ε              on { $ }          <- chosen through FOLLOW(tail)
```
Generated method for `tail` (excerpt):
```python
def parse_tail(self):
    tok = self.peek()
    if tok in _P1:                 # tail -> '+' NUM tail
        _1 = self.expect("'+'"); _2 = self.expect('NUM'); _3 = self.parse_tail()
        return make_node('tail', [Node("'+'", value=_1), Node('NUM', value=_2), _3])
    elif tok in _P2:               # tail -> ε
        return make_node('tail', [])
    raise self._error(_ALL_tail)
```
Parsing `1 + 2` gives:
```
expr
├── NUM '1'
└── tail
    ├── '+' '+'
    ├── NUM '2'
    └── tail
```


## Features

Required (all implemented and covered by tests):
- [x] Grammar file format with tokens, rules, alternatives, epsilon and semantic actions that build AST nodes
- [x] Standalone Python parser generated from a grammar (LL(1) recursive descent)
- [x] Grammar checks: undefined symbols, unreachable and unproductive nonterminals, LL(1) conflicts (FIRST/FIRST and FIRST/FOLLOW), left recursion, bad actions, invalid grammar syntax - with line numbers
- [x] FIRST / FOLLOW / nullable computation and LL(1) table construction written from scratch
- [x] AST classes (`Node`) with parent/child links, readable tree, JSON, optional Graphviz DOT text
- [x] Calculator demo (integers, decimals, `+ - * /`, `^`, unary minus, parentheses, precedence, left/right associativity, evaluation, syntax errors)
- [x] JSON demo (objects, arrays, strings with escapes, numbers, true/false/null, nesting, malformed-input errors); Python's `json` module is **not** used by the parser
- [x] Generated code committed under `examples/generated/`

Stretch goals:
- [ ] Second target language - **not attempted**
- [ ] Self-hosting (generator's own grammar parsed by a generated parser) - **not attempted**
- [x] (extra) Graphviz DOT output of the AST (`--dot`; text only, rendering needs Graphviz installed)

## Architecture
```
 grammar file ──► grammar_loader ──► Grammar ──► grammar_validator ──► issues
 (.grammar)       (scanner+parser)   (objects)        │
                                          ┌───────────┘
                                          ▼
                                   first_follow ──► parsing_table ──► conflicts
                                   (NULLABLE,FIRST,    (LL(1) table)
                                    FOLLOW)                 │
                                                            ▼
                         ast_nodes.py ──────────►  code_generator ──► <name>_parser.py
                         (copied into output)                         (standalone)
 main.py (CLI) and api.py (one-call pipeline) drive these modules; error_handler.py holds diagnostics.
```


Key data structures: 

`Grammar` (tokens, literals, productions, nonterminals), `Production(lhs, rhs, action, line)`, FIRST/FOLLOW as `dict[str, set[str]]`, table as `dict[nonterminal][terminal] -> [production index]`, `Conflict`, `Issue`, and the generated `Node(kind, children, value, parent)`. Details: `docs/architecture.md`.

## Installation

Requires Python 3.8+ (developed on 3.12). The generator and the generated parsers use only the standard library; `pytest` is only needed for tests.
```bash

cd cd submissions/P05
python -m venv .venv 
source .venv/bin/activate  # For Linux/macOS:
.venv\Scripts\Activate.ps1   # Windows PowerShell
pip install -r requirements.txt
```

## Usage

```bash
python main.py validate grammars/calculator.grammar     # check grammar
python main.py analyze  grammars/calculator.grammar     # productions, FIRST, FOLLOW
python main.py table    grammars/calculator.grammar     # LL(1) table
python main.py generate grammars/calculator.grammar     # -> examples/generated/calculator_parser.py
python main.py generate grammars/json.grammar           # -> examples/generated/json_parser.py
```
Exit code 0 = success, 1 = grammar errors/conflicts, 2 = file errors.

Generated parsers run on their own (no generator needed):
```bash
python examples/generated/calculator_parser.py -e "2 + 3 * 4"
python examples/generated/calculator_parser.py --lines -f examples/calculator/input.txt
python examples/generated/calculator_parser.py            # interactive prompt
python examples/generated/json_parser.py -f examples/json/input.json
python examples/generated/json_parser.py -e '{"a": [1, 2]}' --json
```
Options: `-e TEXT`, `-f FILE`, `--lines` (one input per line), `--json`, `--dot`, `--no-tree`. Input is also read from stdin when piped.

Example run:
```
$ python examples/generated/calculator_parser.py -e "2 + 3 * 4"
Input: 2 + 3 * 4
AST:
BinOp '+'
├── Number 2
└── BinOp '*'
    ├── Number 3
    └── Number 4
Result: 14
```
A conflicting grammar (`s : 'a' 'b' | 'a' 'c' ;`) is rejected:
```
error[LL1_CONFLICT]: bad.grammar: LL(1) conflict (FIRST/FIRST) in 's' on lookahead 'a': 2 productions apply: [0] s -> 'a' 'b' (line 1); [1] s -> 'a' 'c' (line 1)
  hint: left-factor the common prefix, or remove left recursion
No parser generated: fix the errors/conflicts above.
```

## Examples and results
All files below are produced by running the generated parsers (re-checked by the tests).

**Calculator** (`examples/calculator/expected_output.txt`):

| Input | Result |
| `2 + 3 * 4` | 14 |
| `4-2+2^4` | 18 |
| `10 / 2 - 3` | 2 |
| `5 + (3 * 2)` | 11 |
| `10 - 4 - 3` (left assoc.) | 3 |
| `2 ^ 3 ^ 2` (right assoc.) | 512 |
| `-2 ^ 2` | -4 |

Invalid input (`examples/calculator/expected_invalid_output.txt`):
```
Input: 2 + * 3
Syntax error at line 1, column 5: unexpected '*', expected one of: '(', '-', NUMBER
    2 + * 3
        ^
Input: 10 / 0
...
Evaluation error: division by zero
Input: 4 $ 4
Lexical error at line 1, column 3: unexpected character '$'
```
**JSON** (`examples/json/expected_output.txt` shows the full AST and Python value of `examples/json/input.json`); malformed cases (`examples/json/expected_invalid_output.txt`):
```
Input: [1, 2,]
Syntax error at line 1, column 7: unexpected ']', expected one of: '[', 'false', 'null', 'true', '{', NUMBER, STRING
Input: {"a" 1}
Syntax error at line 1, column 6: unexpected NUMBER '1', expected ':'
Input: [1 2]
Syntax error at line 1, column 4: unexpected NUMBER '2', expected one of: ',', ']'
```

## Testing

**Test result:** All 78 tests passed successfully using pytest.

Command: `python -m pytest -q`


## Limitations and future work


- Only LL(1) grammars; left recursion and common prefixes must be removed by hand (the tool tells you). No LALR(1) backend.
- Output language is Python only; no self-hosting.
- Semantic actions are single Python expressions (`$1..$n`); `$` inside string literals of an action is not supported; actions are not sandboxed (they are your code).
- Error messages are position-based; there is no error recovery - parsing stops at the first error. Lexical errors report the first bad character (e.g. an unterminated JSON string says "unexpected character '\"'").
- Lists are right-recursive, so nesting/length depth uses Python recursion (the generated parser raises the recursion limit to 10000; very deep inputs may still fail).
- Literal tokens use maximal munch against named tokens, so `'if'` and an `IDENT` token tie to the literal; no lexer states. AST nodes do not store source positions.
- Calculator: no `.5` or exponent notation.
- Future work: AST source positions, error recovery, LL(k)/LALR(1), more target languages, self-hosting.

## Demo Link

[Watch the project demo](https://youtube.com/shorts/qAsUSl2lvP0?feature=share)

## Credits and references

- Aho, Lam, Sethi, and Ullman, *Compilers: Principles, Techniques, and Tools*, 2nd Edition, Chapter 4.4 — Top-Down Parsing, FIRST and FOLLOW sets, and LL(1) parsing.
- Terence Parr, *Language Implementation Patterns* — Concepts related to recursive-descent parsers.
- Yacc and ANTLR documentation — Reference for the concept of annotated grammars. No code or parser generator was copied or used.
- RFC 8259 — JSON grammar and syntax specification.
- Python standard library modules used: `re`, `json` (for AST JSON output), `argparse`, and `dataclasses`.
- `pytest` — Used for automated testing.