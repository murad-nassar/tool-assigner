# CLAUDE.md

Project design and rules: see `TOOL_ASSIGNER_OVERVIEW.md`.

## Commands

- Run: `.venv\Scripts\python -m tool_assigner` (writes to `outputs/`)
- Test: `.venv\Scripts\python -m pytest`
- Build the ISO tool library: `.venv\Scripts\python -m tool_assigner.library`
  (rewrites `tool_library/iso_tools.json`)

## Tool library data

- `tool_library/reference/` holds the ISO standards as PDFs (ISO 10911:2017,
  ISO 235:2016). They are read-only: never edit, move, rename or commit them.
  The folder is gitignored.
- The PDFs are not the source of truth. They are partial previews and not
  fully readable.
- The source of truth for tool data is `tool_library/endmills_iso10911.md`
  and `tool_library/drills_iso235.md`. Their content was checked manually
  against the standards. Build and change tool data from these files, not
  from the PDFs.
- `tool_library/data/*.csv` are copies of the md tables, and
  `tool_library/iso_tools.json` is generated from them, keeping only the tool
  IDs listed in `tool_library/build_config.json`. Never edit the JSON by
  hand. To change tool data: edit the md file, then the matching CSV, then
  rebuild. The tests check that all three agree.

## Repo rules

- Keep the repo clean: no scratch, debug or output files. Write those to the
  gitignored `outputs/` folder or a temp folder.
- Code goes in a package folder; tests go in `tests/`.
  `legacy/tool_selector.py` is old reference code, not part of the package.
- Folders: `config/` (rules config), `examples/` (example part metadata),
  `tool_library/` (tool library, its ISO source docs and reference PDFs),
  `legacy/` (old code).
- Check `git status` before every commit.
- Commit by logical change, not by file: related changes (including
  small setup work) go in one commit. Split only when changes are unrelated.
- Commit messages: short, plain, imperative, under 60 characters.
  No prefixes (like `feat:`), no emojis, no Co-Authored-By lines.
- Never commit outputs, secrets or large data.
- Ask before pushing or rewriting history.
