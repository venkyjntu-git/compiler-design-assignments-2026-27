"""Grammar loader: reads a .grammar file and builds a Grammar object.

Grammar file format (see docs/architecture.md and the files in grammars/):

    %name  calculator              # name used for the generated parser
    %token NUMBER /[0-9]+/         # named token = regular expression
    %skip  /[ \t\r\n]+/            # text the lexer throws away
    %start expr                    # start symbol (default: first rule)
    %code                          # Python helpers copied into the parser
    def helper(x): return x
    %endcode

    expr : term expr_tail  { make(...) }   # semantic action = Python expression
         | '(' expr ')'    { $2 }          # $1..$n = values of the RHS symbols
         | epsilon         { [] }          # empty alternative (also: ε)
         ;

Quoted strings such as '+' are literal tokens and need no %token line.
The loader works in two steps: (1) a line-based pass for % directives and
(2) a small hand-written scanner + parser for the rules section.
"""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .error_handler import GrammarError

# $1, $2 ... inside a semantic action refer to the RHS symbols by position.
ACTION_REF = re.compile(r"\$(\d+)")


@dataclass
class Production:
    lhs: str
    rhs: List[str]
    action: Optional[str]
    line: int
    rhs_lines: List[int] = field(default_factory=list)
    index: int = -1          # global production number (0-based)

    def rhs_text(self) -> str:
        return " ".join(self.rhs) if self.rhs else "ε"

    def __str__(self) -> str:
        return f"{self.lhs} -> {self.rhs_text()}"


class Grammar:
    """In-memory form of a grammar file."""

    def __init__(self):
        self.name = "parser"
        self.tokens: Dict[str, str] = {}        # NAME -> regex
        self.token_lines: Dict[str, int] = {}
        self.literals: Dict[str, str] = {}      # "'+'" -> "+"
        self.skip: List[str] = []
        self.start: Optional[str] = None
        self.start_line: Optional[int] = None
        self.code: str = ""
        self.productions: List[Production] = []
        self.nonterminals: List[str] = []       # in order of definition
        self.rule_lines: Dict[str, int] = {}

    @property
    def terminals(self) -> List[str]:
        return list(self.literals) + list(self.tokens)

    def is_terminal(self, sym: str) -> bool:
        return sym in self.tokens or sym in self.literals

    def is_nonterminal(self, sym: str) -> bool:
        return sym in self.rule_lines

    def productions_for(self, nt: str) -> List[Production]:
        return [p for p in self.productions if p.lhs == nt]


# --------------------------------------------------------------------------
# Step 1: directives
# --------------------------------------------------------------------------
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _regex_from(rest: str, lineno: int) -> str:
    rest = rest.strip()
    if len(rest) < 2 or rest[0] != "/" or rest[-1] != "/":
        raise GrammarError("a regular expression must be written between slashes, e.g. /[0-9]+/", lineno)
    pattern = rest[1:-1]
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        raise GrammarError(f"invalid regular expression {pattern!r}: {exc}", lineno)
    if compiled.match(""):
        raise GrammarError(f"regular expression {pattern!r} can match the empty string", lineno,
                           "the lexer would loop forever; make it match at least one character")
    return pattern


def _read_directives(text: str, grammar: Grammar) -> str:
    """Consume % directives / %code blocks; return rules text with the same line numbers."""
    rules_lines: List[str] = []
    code_lines: List[str] = []
    in_code = False
    code_start = 0
    for lineno, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if in_code:
            if stripped == "%endcode":
                in_code = False
            else:
                code_lines.append(raw)
            rules_lines.append("")
            continue
        if not stripped.startswith("%"):
            rules_lines.append(raw)
            continue
        rules_lines.append("")
        parts = stripped.split(None, 1)
        directive = parts[0]
        rest = parts[1] if len(parts) > 1 else ""
        if directive == "%code":
            in_code = True
            code_start = lineno
        elif directive == "%endcode":
            raise GrammarError("%endcode without a matching %code", lineno)
        elif directive in ("%name", "%start"):
            name = rest.split("#")[0].strip()
            if not _NAME.match(name):
                raise GrammarError(f"{directive} needs an identifier, got {name!r}", lineno)
            if directive == "%name":
                grammar.name = name
            else:
                grammar.start, grammar.start_line = name, lineno
        elif directive == "%token":
            sub = rest.split(None, 1)
            if len(sub) != 2 or not _NAME.match(sub[0]):
                raise GrammarError("usage: %token NAME /regex/", lineno)
            if sub[0] in grammar.tokens:
                raise GrammarError(f"token {sub[0]} is defined twice", lineno)
            grammar.tokens[sub[0]] = _regex_from(sub[1], lineno)
            grammar.token_lines[sub[0]] = lineno
        elif directive == "%skip":
            grammar.skip.append(_regex_from(rest, lineno))
        else:
            raise GrammarError(f"unknown directive {directive}", lineno,
                               "valid directives: %name %token %skip %start %code %endcode")
    if in_code:
        raise GrammarError("%code block is never closed", code_start, "add a line containing only %endcode")
    grammar.code = "\n".join(code_lines).strip("\n")
    return "\n".join(rules_lines)


# --------------------------------------------------------------------------
# Step 2: scanner for the rules section
# --------------------------------------------------------------------------
def _scan_action(text: str, i: int, line: int):
    """Return (action_text, next_index, lines_consumed); braces must balance."""
    n, j, depth = len(text), i, 0
    while j < n:
        ch = text[j]
        if ch in "'\"":                      # skip Python string literals
            k = j + 1
            while k < n and text[k] != ch:
                if text[k] == "\\":
                    k += 1
                k += 1
            j = k + 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                body = text[i + 1:j]
                return body.strip(), j + 1, body.count("\n")
        j += 1
    raise GrammarError("semantic action '{' is never closed", line)


def _scan(text: str):
    """Turn the rules text into (kind, value, line) tuples."""
    tokens, i, n, line = [], 0, len(text), 1
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
        elif c.isspace():
            i += 1
        elif c == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j < 0:
                raise GrammarError("comment /* is never closed", line)
            line += text.count("\n", i, j)
            i = j + 2
        elif c == "ε":
            tokens.append(("EPS", "ε", line))
            i += 1
        elif c.isalpha() or c == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            tokens.append(("EPS", word, line) if word == "epsilon" else ("IDENT", word, line))
            i = j
        elif c in "'\"":
            j, buf = i + 1, []
            while True:
                if j >= n or text[j] == "\n":
                    raise GrammarError("unterminated quoted token", line)
                if text[j] == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if text[j] == c:
                    break
                buf.append(text[j])
                j += 1
            if not buf:
                raise GrammarError("empty quoted token", line)
            tokens.append(("STRING", "".join(buf), line))
            i = j + 1
        elif c == ":" or text.startswith("->", i) or text.startswith("::=", i):
            width = 3 if text.startswith("::=", i) else (2 if text.startswith("->", i) else 1)
            tokens.append(("COLON", ":", line))
            i += width
        elif c == "|":
            tokens.append(("PIPE", "|", line))
            i += 1
        elif c == ";":
            tokens.append(("SEMI", ";", line))
            i += 1
        elif c == "{":
            body, i, used = _scan_action(text, i, line)
            tokens.append(("ACTION", body, line))
            line += used
        else:
            raise GrammarError(f"unexpected character {c!r}", line)
    return tokens


# --------------------------------------------------------------------------
# Step 3: parse the rule tokens
# --------------------------------------------------------------------------
def _parse_rules(tokens, grammar: Grammar) -> None:
    pos, total = 0, len(tokens)

    def describe(tok):
        return {"IDENT": tok[1], "STRING": repr(tok[1]), "ACTION": "a { } action",
                "COLON": "':'", "PIPE": "'|'", "SEMI": "';'", "EPS": "epsilon"}[tok[0]]

    while pos < total:
        kind, lhs, line = tokens[pos]
        if kind != "IDENT":
            raise GrammarError(f"expected a rule name but found {describe(tokens[pos])}", line,
                               "did you forget the ';' that ends the previous rule?")
        pos += 1
        if pos >= total or tokens[pos][0] != "COLON":
            raise GrammarError(f"expected ':' after rule name '{lhs}'", line)
        pos += 1
        if lhs in grammar.rule_lines:
            raise GrammarError(f"rule '{lhs}' is defined twice (first on line {grammar.rule_lines[lhs]})", line,
                               "put all alternatives of a rule together, separated by '|'")
        if lhs in grammar.tokens:
            raise GrammarError(f"'{lhs}' is used both as a token and as a rule name", line)
        grammar.rule_lines[lhs] = line
        grammar.nonterminals.append(lhs)

        while True:                       # one iteration = one alternative
            rhs, rhs_lines, action, saw_eps = [], [], None, False
            alt_line = tokens[pos][2] if pos < total else line
            while pos < total and tokens[pos][0] in ("IDENT", "STRING", "EPS"):
                k, v, ln = tokens[pos]
                if k == "EPS":
                    saw_eps = True
                else:
                    if k == "STRING":
                        name = "'" + v + "'"
                        grammar.literals[name] = v
                    else:
                        name = v
                    rhs.append(name)
                    rhs_lines.append(ln)
                pos += 1
            if saw_eps and rhs:
                raise GrammarError("epsilon cannot be combined with other symbols", alt_line)
            if pos < total and tokens[pos][0] == "ACTION":
                action = tokens[pos][1] or None
                pos += 1
            grammar.productions.append(Production(lhs, rhs, action, alt_line, rhs_lines))
            if pos < total and tokens[pos][0] == "PIPE":
                pos += 1
                continue
            if pos < total and tokens[pos][0] == "SEMI":
                pos += 1
                break
            bad_line = tokens[pos][2] if pos < total else line
            found = describe(tokens[pos]) if pos < total else "end of file"
            raise GrammarError(f"expected '|' or ';' but found {found}", bad_line,
                               "every rule ends with ';' and a { action } must be the last item of an alternative")

    for i, p in enumerate(grammar.productions):
        p.index = i


def parse_grammar(text: str) -> Grammar:
    """Parse grammar text. Raises GrammarError for syntax problems."""
    grammar = Grammar()
    rules_text = _read_directives(text, grammar)
    _parse_rules(_scan(rules_text), grammar)
    if grammar.start is None and grammar.nonterminals:
        grammar.start = grammar.nonterminals[0]
        grammar.start_line = grammar.rule_lines[grammar.start]
    return grammar


def load_grammar(path: str) -> Grammar:
    with open(path, encoding="utf-8") as handle:
        return parse_grammar(handle.read())
