# Tool library

The tools the assigner can choose from, and the ISO standards they come from.

| Path | What it is |
|---|---|
| `tool_config.json` | The tool library the assigner reads today: a small 9-tool example. It will be replaced by `iso_tools.json`. |
| `iso_tools.json` | The ISO library: 20 common tools (10 end mills, 10 drills), **generated**. Don't edit it by hand. The assigner doesn't read it yet. |
| `build_config.json` | Which tools go in the library, as lists of tool IDs, and the drill point angle. |
| `data/` | The ISO tables as CSV, copied from the two md files. The generator reads these. |
| `endmills_iso10911.md` | End mill sizes from ISO 10911:2017. **Source of truth** for end mill data. |
| `drills_iso235.md` | Drill sizes from ISO 235:2016. **Source of truth** for drill data. |
| `reference/` | The ISO standards as PDFs. Read-only, not in git, and not the source of truth: they're partial previews. |

The two md files were checked by hand against the standards. Build and change tool data from them, not from the PDFs.

## Rebuilding the library

```
.venv\Scripts\python -m tool_assigner.library
```

This builds every tool the ISO tables give (126 end mills, 342 drills), checks them, and writes the ones listed in `build_config.json` to `iso_tools.json`.

To change which tools are in the library, edit the ID lists in `build_config.json` and rebuild. IDs follow the patterns in section 3.3 of `endmills_iso10911.md` and section 4.3 of `drills_iso235.md` (for example `EM-SQ-D6-Z4-L`, `DR-JB-D8p5`). An ID that isn't in the ISO tables stops the build with an error. Use `"tools": "all"` to include every size of that type.

To change tool data, edit the md file first, then the matching CSV in `data/`, then rebuild. The tests check that the CSVs match the md tables and that `iso_tools.json` matches what the generator builds now.
