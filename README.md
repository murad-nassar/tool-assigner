# Tool assigner

A rule-based system that picks cutting tools (end mills and drills) for the
slots, pockets and holes on a part, and explains every choice.

See [TOOL_ASSIGNER_OVERVIEW.md](TOOL_ASSIGNER_OVERVIEW.md) for the full
design: inputs, outputs, selection rules and machining best practices.

## Files

- `metadata.json`: example part and feature description
- `tool_config.json`: example tool library
- `tool_selector.py`: older implementation, kept for reference only
