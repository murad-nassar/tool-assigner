# CLAUDE.md

Project design and rules: see `TOOL_ASSIGNER_OVERVIEW.md`.

## Commands

- Run: `.venv\Scripts\python -m tool_assigner` (writes to `outputs/`)
- Test: `.venv\Scripts\python -m pytest`

## Repo rules

- Keep the repo clean: no scratch, debug or output files. Write those to the
  gitignored `outputs/` folder or a temp folder.
- Code goes in a package folder; tests go in `tests/`.
  `tool_selector.py` at the root is legacy reference code, not part of the package.
- Check `git status` before every commit.
- Commit by logical change, not by file: related changes (including
  small setup work) go in one commit. Split only when changes are unrelated.
- Commit messages: short, plain, imperative, under 60 characters.
  No prefixes (like `feat:`), no emojis, no Co-Authored-By lines.
- Never commit outputs, secrets or large data.
- Ask before pushing or rewriting history.
