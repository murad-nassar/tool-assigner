# Tool assigner

A rule-based system that picks cutting tools (end mills and drills) for the
slots, pockets and holes on a part, and explains every choice.

See [TOOL_ASSIGNER_OVERVIEW.md](TOOL_ASSIGNER_OVERVIEW.md) for the full
design: inputs, outputs, the rules applied today and future considerations.

## Usage

```
python -m tool_assigner
```

Reads `metadata.json`, `tool_config.json` and `rules_config.json` and writes
`outputs/assignments.json` and `outputs/summary.txt`. Use `--metadata`,
`--tools`, `--rules` and `--out` to point at other files, and `--quiet` to log
only warnings and errors.

## Tests

```
python -m venv .venv
.venv\Scripts\python -m pip install pytest
.venv\Scripts\python -m pytest
```

## Files

- `tool_assigner/`: the package (parsing, rules, scoring, optimizer, output)
- `tests/`: unit and end-to-end tests
- `rules_config.json`: rule thresholds and scoring weights
- `metadata.json`: example part and feature description (fixed format)
- `tool_config.json`: example tool library
- `tool_selector.py`: older implementation, kept for reference only
