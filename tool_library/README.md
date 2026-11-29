# Tool library

The tools the assigner can choose from, and the ISO standards they come from.

| Path | What it is |
|---|---|
| `tool_config.json` | The tool library the assigner reads today: a small 9-tool example. It will be replaced by `iso_tools.json`. |
| `iso_tools.json` | The full ISO library (126 end mills, 342 drills), **generated**. Don't edit it by hand. The assigner doesn't read it yet. |
| `build_config.json` | What to generate: series, flute counts, a diameter range and the drill point angle. By default every ISO size. |
| `data/` | The ISO tables as CSV, copied from the two md files. The generator reads these. |
| `endmills_iso10911.md` | End mill sizes from ISO 10911:2017. **Source of truth** for end mill data. |
| `drills_iso235.md` | Drill sizes from ISO 235:2016. **Source of truth** for drill data. |
| `reference/` | The ISO standards as PDFs. Read-only, not in git, and not the source of truth: they're partial previews. |

The two md files were checked by hand against the standards. Build and change tool data from them, not from the PDFs.

## Rebuilding the library

```
.venv\Scripts\python -m tool_assigner.library
```

This reads `data/` and `build_config.json` and rewrites `iso_tools.json`.

To change tool data, edit the md file first, then the matching CSV in `data/`, then rebuild. The tests check that the CSVs match the md tables and that `iso_tools.json` matches what the generator builds now.
