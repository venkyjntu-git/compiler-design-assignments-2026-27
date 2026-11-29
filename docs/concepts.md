# Concepts in simple language

**Parser generator.** A program that writes parsers. You give it a grammar; it gives you parser source code. It is a compiler whose source language is "grammar files" and whose target language is Python.

**Parser vs parser generator.** A parser reads a program text and builds a tree. A parser generator reads a *description of a language* and produces such a parser. The generator runs once; the parser runs every time you parse.

**Context-free grammar (CFG).** A set of rules `A -> α` that describes a language: left side is one nonterminal, right side is a string of terminals and nonterminals. "Context-free" = a rule can be applied wherever A appears, whatever surrounds it.

**Terminals / non-terminals.** Terminals are the basic tokens (`NUMBER`, `'+'`); they appear in the input. Non-terminals (`expr`, `term`) are names for groups of strings; they are defined by rules and never appear in the input.

**LL(1) parser.** Reads input Left-to-right, makes a Leftmost derivation, looks 1 token ahead. At each nonterminal it looks at the next token and chooses exactly one production. If two productions are possible, the grammar is not LL(1).

**FIRST and FOLLOW.** `FIRST(α)` = tokens that can start α. `FOLLOW(A)` = tokens that can come right after A. FIRST tells when a production *starts*; FOLLOW tells when an empty production may be used.

**Parsing table.** A table `M[A, a]`: which production to use for nonterminal A when the lookahead is `a`. Empty cell = syntax error. Two entries in a cell = conflict.

**Semantic action.** Code attached to a production that runs when the production is recognised, e.g. `{ Node('BinOp', [$1, $3]) }`. It is how a plain recogniser becomes something that builds a tree or computes a value.

**Abstract Syntax Tree (AST).** A tree with only the meaningful structure: operators and operands, objects and members. Parentheses, commas and other punctuation are not stored; the tree shape already encodes precedence.

**Grammar-to-source-code generation.** For each nonterminal the generator writes a function. The function tests the lookahead against each production's PREDICT set, calls `expect(token)` for terminals and `parse_X()` for nonterminals, and finally runs the action. The parsing table is "compiled into" `if/elif` branches.

## Complete worked example
Grammar (`grammars/worked_example.grammar`):
```
%token NUM /[0-9]+/
%skip  /[ ]+/
expr : NUM tail ;
tail : '+' NUM tail | epsilon ;
```
**Step 1 - Nullable.** `tail -> ε`, so `tail` is nullable; `expr` is not.

**Step 2 - FIRST.** `FIRST(expr) = FIRST(NUM tail) = {NUM}`. `FIRST(tail) = {'+'} ∪ {ε}`.

**Step 3 - FOLLOW.** `$ ∈ FOLLOW(expr)` (start). `expr -> NUM tail` puts `FOLLOW(expr)` into `FOLLOW(tail)`, so `FOLLOW(tail) = {$}`. (Run `python main.py analyze grammars/worked_example.grammar` to see the tool's output.)

**Step 4 - Table.**
| nonterminal | NUM | '+' | $ |
|---|---|---|---|
| expr | expr -> NUM tail | | |
| tail | | tail -> '+' NUM tail | tail -> ε |

No cell has two entries => the grammar is LL(1). (`tail -> ε` is in column `$` because `$ ∈ FOLLOW(tail)`.)

**Step 5 - Generated parser** (real excerpt, `python main.py generate grammars/worked_example.grammar`):
```python
def parse_expr(self):
    tok = self.peek()
    if tok in _P0:                       # _P0 = {'NUM'}
        _1 = self.expect('NUM')
        _2 = self.parse_tail()
        return make_node('expr', [Node('NUM', value=_1), _2])
    raise self._error(_ALL_expr)

def parse_tail(self):
    tok = self.peek()
    if tok in _P1:                       # _P1 = {'+'}
        _1 = self.expect("'+'"); _2 = self.expect('NUM'); _3 = self.parse_tail()
        return make_node('tail', [Node("'+'", value=_1), Node('NUM', value=_2), _3])
    elif tok in _P2:                     # _P2 = {'$'}  (epsilon)
        return make_node('tail', [])
    raise self._error(_ALL_tail)
```
**Step 6 - Parse `1 + 2`.** Tokens: `NUM(1) '+' NUM(2) $`.
`parse_expr`: lookahead NUM -> production 0 -> consume `1` -> `parse_tail`: lookahead `+` -> production 1 -> consume `+`, `2` -> `parse_tail`: lookahead `$` -> production 2 (ε) -> return. Then `expect($)` succeeds.

**Step 7 - AST (real output).**
```
expr
├── NUM '1'
└── tail
    ├── '+' '+'
    ├── NUM '2'
    └── tail
```
Invalid input `1 + +` gives: `Syntax error at line 1, column 5: unexpected '+', expected NUM`.
