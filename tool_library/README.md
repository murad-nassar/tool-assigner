# Tool library

The tools the assigner can choose from, and the ISO standards they come from.

| Path | What it is |
|---|---|
| `tool_config.json` | The tool library the assigner reads. Today it's a small 9-tool example. It will be replaced by a library generated from the ISO data below. |
| `endmills_iso10911.md` | End mill sizes from ISO 10911:2017. **Source of truth** for end mill data. |
| `drills_iso235.md` | Drill sizes from ISO 235:2016. **Source of truth** for drill data. |
| `reference/` | The ISO standards as PDFs. Read-only, not in git, and not the source of truth: they're partial previews. |

The two md files were checked by hand against the standards. Build and change tool data from them, not from the PDFs.
