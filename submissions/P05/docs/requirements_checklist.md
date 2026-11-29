# Requirement checklist

Status values are only "Implemented + tested" where a test in `tests/` exercises the feature. Test status caveat: see README "Testing".

| # | Requirement | Implementation | Test |
|---|---|---|---|
| A1 | Token definitions | `%token`, quoted literals, `%skip` - `grammar_loader.py` | `test_grammar_loader.py::test_loads_tokens_rules_and_start`, `test_directives_and_code_block` |
| A2 | Production rules, alternatives, terminals/non-terminals | `grammar_loader._parse_rules` | `test_loads_tokens_rules_and_start` |
| A3 | Semantic actions building AST | `{ ... }` with `$n`; `code_generator._action_code` | `test_action_is_captured_with_nested_braces_and_strings`, `test_custom_action_and_hook` |
| A4 | Epsilon productions | `epsilon` / `ε` / empty alternative | `test_epsilon_forms_are_empty_productions` |
| A5 | Example grammar files | `grammars/*.grammar`, `docs/architecture.md` | `test_real_grammar_files_load` |
| B1-2 | Read, parse, validate grammar | `grammar_loader.py`, `grammar_validator.py` | `test_grammar_loader.py`, `test_validation.py` |
| B3 | FIRST / FOLLOW | `first_follow.py` | `test_first_follow.py` |
| B4 | LL(1) table | `parsing_table.build_ll1_table` | `test_textbook_grammar_is_ll1_with_expected_cells` |
| B5 | Conflict detection | `Conflict`, FIRST/FIRST and FIRST/FOLLOW | `test_first_first_conflict_detected`, `test_first_follow_conflict_detected` |
| B6 | Generate Python recursive descent source | `code_generator.py` | `test_code_generation.py` |
| B7 | Generated parser independent | embedded runtime, stdlib only | `test_generated_source_is_valid_python_and_standalone`, `test_generated_parser_runs_as_script_outside_project` |
| B* | Core algorithms self-implemented | no parser-generator libs used | (code inspection; `requirements.txt` has only test tools) |
| C1 | Undefined symbols | `check_undefined` | `test_undefined_nonterminal_with_line` |
| C2 | Unreachable non-terminals | `reachable_set` (warning) | `test_unreachable_nonterminal_is_warning` |
| C3 | Unproductive non-terminals | `productive_set` (error) | `test_unproductive_nonterminal_is_error` |
| C4 | LL(1) conflicts | `parsing_table.py`, CLI `LL1_CONFLICT` | `test_cli_refuses_bad_grammars` |
| C5 | Invalid grammar definitions + messages with location | `GrammarError`, `Issue.line` | loader error tests, `test_issue_formatting_contains_location_and_code` |
| D1-3 | AST classes, actions, parent-child | `ast_nodes.py` | `test_ast_nodes.py`, `test_ast_structure_and_parent_links` |
| D4 | Readable AST output | `Node.pretty` | `test_output_formats` |
| D5 | JSON representation | `Node.to_json` / `to_dict` | `test_output_formats`, `test_ast_shape_and_json` |
| E | Calculator: numbers, + - * /, parentheses, precedence, associativity | `grammars/calculator.grammar` | `test_calculator.py` (required expressions, associativity, precedence) |
| E | Evaluate, detect invalid, meaningful errors | `post_process`, `ParseError` | `test_syntax_errors_have_positions`, `test_evaluation_errors` |
| E | Show generated source and real results | `examples/generated/calculator_parser.py`, `examples/calculator/expected_*output.txt` | `test_example_output_files_match`, `test_committed_generated_files_are_up_to_date` |
| F | JSON: objects, arrays, strings, numbers, booleans, null, nesting | `grammars/json.grammar` | `test_json_parser.py` |
| F | Malformed JSON with messages; no `json` module in parser | actions in grammar; own `unescape` | `test_invalid_json_is_rejected_with_location`, `test_agrees_with_reference_on_accept_reject` |
| CLI | validate / analyze / table / generate | `main.py` | `test_cli_generate_validate_analyze_table` |
| Docs | README (official order), architecture, concepts, viva | `README.md`, `docs/` | n/a |
| Deliverable | Generated code under `examples/generated/` | committed | `test_committed_generated_files_are_up_to_date` |
| Stretch | Two target languages / self-hosting | **not implemented** | - |
