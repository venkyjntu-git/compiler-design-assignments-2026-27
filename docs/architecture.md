# Architecture

## Pipeline
```
.grammar file
   │  grammar_loader.py     (1) directives  (2) scanner  (3) rule parser   -> Grammar
   │  grammar_validator.py  undefined / unproductive / unreachable / left recursion / bad actions -> [Issue]
   │  first_follow.py       NULLABLE -> FIRST -> FOLLOW (fixed-point loops)
   │  parsing_table.py      LL(1) table + Conflict list, PREDICT sets
   │  code_generator.py     Grammar + table -> Python source text
   ▼
examples/generated/<name>_parser.py     (standalone)
```
`api.py` runs everything in one call (`analyze_file`); `main.py` is the CLI; `error_handler.py` defines `GrammarError` (fatal syntax error in the grammar file) and `Issue` (validator diagnostic).

## Grammar file format
| Element | Syntax | Meaning |
|---|---|---|
| name | `%name calculator` | name of the generated parser / file |
| token | `%token NUMBER /[0-9]+/` | named terminal defined by a regex |
| literal | `'+'` in a rule | terminal with no declaration needed (internal name keeps the quotes: `'+'`) |
| skip | `%skip /[ \t\r\n]+/` | text discarded by the lexer |
| start | `%start expr` | start symbol (default: first rule) |
| helpers | `%code` ... `%endcode` | Python code copied into the parser (functions used by actions, optional `post_process(tree)` hook) |
| rule | `a : x y \| z ;` | alternatives separated by `\|`, rule ends with `;` |
| epsilon | `epsilon` or `ε` or an empty alternative | empty production |
| action | `{ python_expression }` at end of an alternative | value of the rule; `$1..$n` = values of RHS symbols (token -> its text, nonterminal -> its action value) |
| comments | `# ...` and `/* ... */` | ignored |

If an alternative has no action the default action builds `Node(rule_name, children)` where each token becomes a leaf `Node(token_name, value=text)`; `None` and nested lists are flattened by `make_node`.

## Data structures
* `Grammar`: `tokens{name: regex}`, `literals{"'+'": "+"}`, `skip[]`, `start`, `code`, `productions[]`, `nonterminals[]` (definition order), `rule_lines{}`.
* `Production(lhs, rhs[], action, line, rhs_lines[], index)`.
* `first`, `follow`: `dict[nonterminal] -> set(terminals)`; `'ε'` marks "can be empty", `'$'` is end of input.
* `table[A][a] -> [production indices]`; more than one index = conflict.
* `Conflict(nonterminal, terminal, productions, kind)`; `Issue(severity, code, message, line, hint)`.
* Runtime (copied into every parser): `Node(kind, children, value, parent)`, `make_node`, `Token`, `ParseError`, `tokenize`, `Parser`.

## Algorithms (where the compiler theory lives)
1. **Scanner/parser of the grammar file** (`grammar_loader.py`) - the generator's own front end.
2. **Nullable / FIRST / FOLLOW** (`first_follow.py`) - fixed-point iteration until no set changes.
3. **LL(1) table + conflict detection** (`parsing_table.py`) - FIRST/FIRST vs FIRST/FOLLOW classification.
4. **Reachability and productivity** (`grammar_validator.py`) - graph search and fixed point.
5. **Left-recursion detection** - cycle search in the graph "A can start with B" (skipping nullable prefixes).
6. **Code generation** (`code_generator.py`) - one `parse_<NT>()` method per nonterminal; PREDICT sets (inverse of the table) select the alternative; actions become `return (<expr>)`.
7. **Generated lexer** - maximal munch over regexes; literals win ties.
8. **Syntax-error reporting** - each nonterminal records which tokens would have been legal at the current position, so messages list "expected one of ...".

## Generated parser layout
```
header docstring | AST runtime | %code block | lexer | PREDICT/hint constants | Parser class | CLI main()
```
It imports only `re`, `sys`, `json` (inside the AST runtime, for JSON output) and `argparse`.

## Design decisions
* LL(1) recursive descent only (one backend) to keep the project small and explainable.
* Left recursion is not rewritten automatically; the validator explains how to do it by hand.
* Actions are Python expressions so the grammar file stays declarative and each action is checked with `compile()`.
