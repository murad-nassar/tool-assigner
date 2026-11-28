# End mills: ISO 10911:2017

Source data for the end mill part of the tool library. All dimensions are in millimetres.

Sections 1 and 2 hold only what the standard says. Section 3 holds this project's own choices (field names, defaults, IDs), so it's always clear which values come from ISO and which were decided here.

## 1. Source

| | |
|---|---|
| Standard | ISO 10911:2017, *Solid hardmetal end mills with cylindrical shank: Dimensions* (third edition, 2017-06) |
| Covers | Solid carbide end mills with plain cylindrical shank (Table 1), and the link to ISO 13399 symbols (Annex A) |
| Local copy | `reference/ISO-10911-2017.pdf` (gitignored). The copy is complete: Table 1 and Annex A are both included. |

## 2. From the standard

### 2.1 Dimensions (Table 1)

- `d1`: cutting diameter
- `d2`: shank diameter
- `l1`: overall length
- `l2`: cutting length (flute length). There's one column for 2 or 3 flutes and one for 4 flutes.
- **Short** and **long** are the two series ("short cutting part" and "long cutting part" in the standard).
- `-` means the standard has no long-series tool for that size.

| d1 | d2 | Short l1 | Short l2 (2 or 3 fl) | Short l2 (4 fl) | Long l1 | Long l2 (2 or 3 fl) | Long l2 (4 fl) |
|---|---|---|---|---|---|---|---|
| 1.0 | 3.0 | 38.0 | 3.0 | 3.0 | - | - | - |
| 1.5 | 3.0 | 38.0 | 3.0 | 4.0 | - | - | - |
| 2.0 | 3.0 | 38.0 | 3.0 | 4.0 | 38.0 | 6.0 | 7.0 |
| 2.0 | 6.0 | 50.0 | 3.0 | 4.0 | 57.0 | 6.0 | 7.0 |
| 2.5 | 3.0 | 38.0 | 3.0 | 4.0 | 38.0 | 7.0 | 8.0 |
| 2.5 | 6.0 | 50.0 | 3.0 | 4.0 | 57.0 | 7.0 | 8.0 |
| 3.0 | 3.0 | 38.0 | 4.0 | 5.0 | 38.0 | 7.0 | 8.0 |
| 3.0 | 6.0 | 50.0 | 4.0 | 5.0 | 57.0 | 7.0 | 8.0 |
| 3.5 | 6.0 | 50.0 | 4.0 | 6.0 | 57.0 | 7.0 | 10.0 |
| 4.0 | 6.0 | 54.0 | 5.0 | 8.0 | 57.0 | 8.0 | 11.0 |
| 4.5 | 6.0 | 54.0 | 5.0 | 8.0 | 57.0 | 8.0 | 11.0 |
| 5.0 | 6.0 | 54.0 | 6.0 | 9.0 | 57.0 | 10.0 | 13.0 |
| 6.0 | 6.0 | 54.0 | 7.0 | 10.0 | 57.0 | 10.0 | 13.0 |
| 7.0 | 8.0 | 58.0 | 8.0 | 11.0 | 63.0 | 13.0 | 16.0 |
| 8.0 | 8.0 | 58.0 | 9.0 | 12.0 | 63.0 | 16.0 | 19.0 |
| 9.0 | 10.0 | 66.0 | 10.0 | 13.0 | 72.0 | 16.0 | 19.0 |
| 10.0 | 10.0 | 66.0 | 11.0 | 14.0 | 72.0 | 19.0 | 22.0 |
| 12.0 | 12.0 | 73.0 | 12.0 | 16.0 | 83.0 | 22.0 | 26.0 |
| 14.0 | 14.0 | 75.0 | 14.0 | 18.0 | 83.0 | 22.0 | 26.0 |
| 16.0 | 16.0 | 82.0 | 16.0 | 22.0 | 92.0 | 26.0 | 32.0 |
| 18.0 | 18.0 | 84.0 | 18.0 | 24.0 | 92.0 | 26.0 | 32.0 |
| 20.0 | 20.0 | 92.0 | 20.0 | 26.0 | 104.0 | 32.0 | 38.0 |

Things to know when reading the table:

- **Two shank sizes:** 2.0, 2.5 and 3.0 mm come with a 3 mm shank (shorter tool) or a 6 mm shank (longer tool). Each is a separate tool.
- **Shank never narrower than the cutter:** `d2 >= d1` in every row. So no tool in this table can cut a wall deeper than its flute length `l2`, because below that the shank would rub against the wall.
- **No long series** for 1.0 and 1.5 mm.

### 2.2 Tolerances

| Dimension | Tolerance | Effect on the real tool |
|---|---|---|
| `d1` cutting diameter | h10 | Never larger than nominal |
| `d2` shank diameter | h6 | Never larger than nominal |
| `l1` overall length (both series) | +2.0 / 0 | Up to 2 mm longer than nominal |
| `l2` up to 10 mm | +1.0 / 0 | Never shorter than nominal |
| `l2` 11 to 22 mm | +1.5 / 0 | Never shorter than nominal |
| `l2` over 22 mm | +2.0 / 0 | Never shorter than nominal |

### 2.3 Centre cutting (clause 5)

- 2-flute end mills **must** be centre cutting (slot drills), so they can plunge straight down.
- End mills with 3 or more flutes **may** be centre cutting. The standard doesn't require it.

### 2.4 Other notes

- Table 1 also applies to end mills with a flatted shank (ISO 3338-2), not only plain shanks (ISO 3338-1).
- The standard doesn't specify the end shape or a corner radius. Figure 1 shows a square end.
- Table 1's title mentions two flutes, but its columns cover 2, 3 and 4 cutting edges. This library uses all three.

### 2.5 ISO 13399 symbols (Annex A)

| Symbol in ISO 10911 | ISO 13399 property | ISO 13399 symbol |
|---|---|---|
| `d1` | Cutting diameter | DC |
| `d2` | Connection diameter, machine side | DCONMS |
| `d2` h6 | Tolerance class of the connection diameter | TCDCONMS |
| `l1` | Overall length | OAL |
| `l2` | Depth of cut, maximum | APMX |

## 3. Project conventions (not from the standard)

### 3.1 JSON fields

| Field | Meaning | Source |
|---|---|---|
| `DC` | Cutting diameter | ISO 10911 Annex A |
| `DCONMS` | Shank diameter | ISO 10911 Annex A |
| `OAL` | Overall length | ISO 10911 Annex A |
| `APMX` | Flute length (maximum depth of cut) | ISO 10911 Annex A |
| `ZEFP` | Number of flutes | ISO 13399 symbol, not in ISO 10911 |
| `RE` | Corner radius | ISO 13399 symbol, not in ISO 10911 |

Plain fields without an ISO code: `id`, `type`, `end_type`, `series`, `center_cutting`, `standard`.

### 3.2 Assumptions and defaults

| Item | Value | Why |
|---|---|---|
| End shape | `end_type: "flat"`, `RE: 0` | The standard doesn't define it, and Figure 1 shows a square end. |
| Centre cutting, 2 flutes | `true` | Required by clause 5. |
| Centre cutting, 3 or 4 flutes | `false` by default (configurable) | The standard says "may". Assuming `false` is the safe choice: the assigner never plans a plunge the tool might not be able to make. If your actual tools are centre cutting, set the default to `true`. |
| Use nominal values | Yes | Safe for fit and reach checks: the real diameter is never larger and the real flute length never shorter. For L/D checks the real tool can be up to 2 mm longer, which is a small effect. |
| Flute counts | 2, 3 and 4 | "2 or 3 cutting edges" share one `l2` column, 4 uses its own. |

### 3.3 Tool IDs

```
EM-SQ-D{DC}-Z{flutes}-{S|L}[-SH{DCONMS}]
```

- `SQ`: square (flat) end.
- `D{DC}`: cutting diameter, with `p` for the decimal point (`D2p5` = 2.5 mm).
- `Z{flutes}`: number of flutes.
- `S` or `L`: short or long series.
- `-SH{DCONMS}`: added only for 2.0, 2.5 and 3.0 mm, which come with two shank sizes.

Examples: `EM-SQ-D10-Z4-S`, `EM-SQ-D10-Z2-L`, `EM-SQ-D2p5-Z2-S-SH6`.

## 4. Building library entries

Each Table 1 row gives up to six tools: short and long series, each with 2, 3 or 4 flutes. The full table gives 126 tools (22 rows × 6, minus the 6 missing long-series tools for 1.0 and 1.5 mm). Which series, flute counts and diameters to include is set in the library build config.

For each row, series and flute count:

1. Skip variants marked `-`.
2. Use the "2 or 3" `l2` column for 2 and 3 flutes, and the "4" column for 4 flutes.
3. Set `center_cutting` from section 3.2.
4. Set `end_type: "flat"`, `RE: 0`, `standard: "ISO 10911:2017"`.

Example entry:

```json
{
  "id": "EM-SQ-D10-Z4-S",
  "type": "endmill",
  "end_type": "flat",
  "series": "short",
  "DC": 10.0,
  "DCONMS": 10.0,
  "OAL": 66.0,
  "APMX": 14.0,
  "RE": 0.0,
  "ZEFP": 4,
  "center_cutting": false,
  "standard": "ISO 10911:2017"
}
```

Checks on the generated library: all dimensions positive, `APMX < OAL`, `DC <= DCONMS`, and unique IDs.
