# Drills: ISO 235:2016

Source data for the drill part of the tool library. All dimensions are in millimetres.

Sections 1 to 3 hold only what the standard says. Section 4 holds this project's own choices (field names, defaults, IDs), so it's always clear which values come from ISO and which were decided here.

## 1. Source

| | |
|---|---|
| Standard | ISO 235:2016, *Parallel shank jobber and stub series drills and Morse taper shank drills* (third edition, 2016-11-01) |
| Covers | Parallel shank twist drills, stub series (section 5, Tables 1 to 3) and jobber series (section 6, Tables 4 to 6). Also Morse taper shank drills (section 7), which this project doesn't use. |
| Local copy | `reference/ISO-235-2016.pdf` (gitignored). **This is a preview and stops after Table 5.** Table 6 (jobber lengths by diameter range), section 7 and Annex A (the ISO 13399 symbols) are missing. |

Only metric values are used. The standard also has inch tables (Tables 2 and 5).

- **Stub series:** short, rigid drills for shallow holes.
- **Jobber series:** the common general-purpose drill, with about twice the flute length of a stub drill.

## 2. Symbols differ from the end mill standard

| Symbol | ISO 235 (drills) | ISO 10911 (end mills) |
|---|---|---|
| `d` | Drill diameter | not used (`d1` is the cutting diameter) |
| `l1` | **Flute length** | **Overall length** |
| `l` | **Overall length** | not used |

Don't reuse the end mill mapping for drills.

## 3. From the standard

### 3.1 How lengths are set

Lengths depend only on the diameter range. A drill with diameter `d` takes the lengths of the row where `over < d <= incl`. All standard diameters in a range share those lengths.

**Intermediate sizes** that aren't in the diameter lists (for example tap drill sizes like 3.3 mm) are allowed. Their lengths also come from the range tables.

Example: an 8.5 mm drill falls in the range over 7.50 up to 8.50. The stub version has a 37 mm flute (79 mm overall) and the jobber version a 75 mm flute (117 mm overall).

**Length variation (Table 3, Note 1):** within one diameter range, `l` and `l1` may vary between the values of the next lower and next upper range. So a real drill can have a slightly shorter flute than its row says (see section 4.2).

### 3.2 Stub series lengths (Table 3)

| over | incl | l1 (flute) | l (overall) |
|---|---|---|---|
| 0.19 | 0.24 | 1.5 | 19 |
| 0.24 | 0.30 | 1.5 | 19 |
| 0.30 | 0.38 | 2.0 | 19 |
| 0.38 | 0.48 | 2.5 | 19 |
| 0.48 | 0.53 | 3.0 | 20 |
| 0.53 | 0.60 | 3.5 | 21 |
| 0.60 | 0.67 | 4.0 | 22 |
| 0.67 | 0.75 | 4.5 | 23 |
| 0.75 | 0.85 | 5.0 | 24 |
| 0.85 | 0.95 | 5.5 | 25 |
| 0.95 | 1.06 | 6.0 | 26 |
| 1.06 | 1.18 | 7.0 | 28 |
| 1.18 | 1.32 | 8.0 | 30 |
| 1.32 | 1.50 | 9.0 | 32 |
| 1.50 | 1.70 | 10 | 34 |
| 1.70 | 1.90 | 11 | 36 |
| 1.90 | 2.12 | 12 | 38 |
| 2.12 | 2.36 | 13 | 40 |
| 2.36 | 2.65 | 14 | 43 |
| 2.65 | 3.00 | 16 | 46 |
| 3.00 | 3.35 | 18 | 49 |
| 3.35 | 3.75 | 20 | 52 |
| 3.75 | 4.25 | 22 | 55 |
| 4.25 | 4.75 | 24 | 58 |
| 4.75 | 5.30 | 26 | 62 |
| 5.30 | 6.00 | 28 | 66 |
| 6.00 | 6.70 | 31 | 70 |
| 6.70 | 7.50 | 34 | 74 |
| 7.50 | 8.50 | 37 | 79 |
| 8.50 | 9.50 | 40 | 84 |
| 9.50 | 10.60 | 43 | 89 |
| 10.60 | 11.80 | 47 | 95 |
| 11.80 | 13.20 | 51 | 102 |
| 13.20 | 14.00 | 54 | 107 |
| 14.00 | 15.00 | 56 | 111 |
| 15.00 | 16.00 | 58 | 115 |
| 16.00 | 17.00 | 60 | 119 |
| 17.00 | 18.00 | 62 | 123 |
| 18.00 | 19.00 | 64 | 127 |
| 19.00 | 20.00 | 66 | 131 |
| 20.00 | 21.20 | 68 | 136 |
| 21.20 | 22.40 | 70 | 141 |
| 22.40 | 23.60 | 72 | 146 |
| 23.60 | 25.00 | 75 | 151 |
| 25.00 | 26.50 | 78 | 156 |
| 26.50 | 28.00 | 81 | 162 |
| 28.00 | 30.00 | 84 | 168 |
| 30.00 | 31.50 | 87 | 174 |
| 31.50 | 33.50 | 90 | 180 |
| 33.50 | 35.50 | 93 | 186 |
| 35.50 | 37.50 | 96 | 193 |
| 37.50 | 40.00 | 100 | 200 |

### 3.3 Jobber series lengths (derived from Table 4)

Table 6, the jobber range table, is missing from the local copy. This table was built from the length groups in Table 4, using the same ranges as the stub table. All 40 rows were checked against the sizes listed in Table 4 and match. Replace it with Table 6 if the full standard becomes available.

| over | incl | l1 (flute) | l (overall) |
|---|---|---|---|
| 0.19 | 0.24 | 2.5 | 19 |
| 0.24 | 0.30 | 3 | 19 |
| 0.30 | 0.38 | 4 | 19 |
| 0.38 | 0.48 | 5 | 20 |
| 0.48 | 0.53 | 6 | 22 |
| 0.53 | 0.60 | 7 | 24 |
| 0.60 | 0.67 | 8 | 26 |
| 0.67 | 0.75 | 9 | 28 |
| 0.75 | 0.85 | 10 | 30 |
| 0.85 | 0.95 | 11 | 32 |
| 0.95 | 1.06 | 12 | 34 |
| 1.06 | 1.18 | 14 | 36 |
| 1.18 | 1.32 | 16 | 38 |
| 1.32 | 1.50 | 18 | 40 |
| 1.50 | 1.70 | 20 | 43 |
| 1.70 | 1.90 | 22 | 46 |
| 1.90 | 2.12 | 24 | 49 |
| 2.12 | 2.36 | 27 | 53 |
| 2.36 | 2.65 | 30 | 57 |
| 2.65 | 3.00 | 33 | 61 |
| 3.00 | 3.35 | 36 | 65 |
| 3.35 | 3.75 | 39 | 70 |
| 3.75 | 4.25 | 43 | 75 |
| 4.25 | 4.75 | 47 | 80 |
| 4.75 | 5.30 | 52 | 86 |
| 5.30 | 6.00 | 57 | 93 |
| 6.00 | 6.70 | 63 | 101 |
| 6.70 | 7.50 | 69 | 109 |
| 7.50 | 8.50 | 75 | 117 |
| 8.50 | 9.50 | 81 | 125 |
| 9.50 | 10.60 | 87 | 133 |
| 10.60 | 11.80 | 94 | 142 |
| 11.80 | 13.20 | 101 | 151 |
| 13.20 | 14.00 | 108 | 160 |
| 14.00 | 15.00 | 114 | 169 |
| 15.00 | 16.00 | 120 | 178 |
| 16.00 | 17.00 | 125 | 184 |
| 17.00 | 18.00 | 130 | 191 |
| 18.00 | 19.00 | 135 | 198 |
| 19.00 | 20.00 | 140 | 205 |

The jobber series stops at 20 mm. The stub series goes to 40 mm.

### 3.4 Standard diameters

**Stub (Table 1), 0.50 to 40.00 mm, 143 sizes:**
- 0.50, 0.80, 1.00, 1.20, 1.50, 1.80, 2.00, 2.20, 2.50, 2.80, 3.00, 3.20, 3.50, 3.80, 4.00, 4.20, 4.50, 4.80, 5.00, 5.20, 5.50, 5.80, 6.00, 6.20, 6.50, 6.80, 7.00, 7.20, 7.50, 7.80, 8.00, 8.20, 8.50, 8.80, 9.00, 9.20, 9.50, 9.80, 10.00, 10.20, 10.50, 10.80, 11.00, 11.20, 11.50, 11.80, 12.00, 12.20, 12.50, 12.80, 13.00, 13.20, 13.50, 13.80, 14.00
- 14.25 to 32.00 in steps of 0.25
- 32.50 to 40.00 in steps of 0.50

**Jobber (Table 4), 0.20 to 20.00 mm, 199 sizes:**
- 0.20, 0.22, 0.25, 0.28, 0.30, 0.32, 0.35, 0.38, 0.40, 0.42, 0.45, 0.48, 0.50, 0.52, 0.55, 0.58, 0.60, 0.62, 0.65, 0.68, 0.70, 0.72, 0.75, 0.78, 0.80, 0.82, 0.85, 0.88, 0.90, 0.92, 0.95, 0.98, 1.00
- 1.05 to 3.00 in steps of 0.05
- 3.10 to 14.00 in steps of 0.10
- 14.25 to 16.00 in steps of 0.25
- 16.50 to 20.00 in steps of 0.50

### 3.5 Other notes from the standard

- **Diameter tolerance:** h8, measured near the point. The real diameter is never larger than nominal.
- **Back taper:** left to the manufacturer.
- **Hand of cutting:** right-hand unless specified otherwise.
- **Shank:** parallel shank, normally without a driving tenon. The standard gives no separate shank diameter.
- **Point angle:** not set by the standard.

## 4. Project conventions (not from the standard)

### 4.1 JSON fields

| Field | Meaning | ISO 235 symbol | Status |
|---|---|---|---|
| `DC` | Drill diameter | `d` | Same as the end mill field |
| `DCONMS` | Shank diameter | none | Same as the end mill field. Set equal to `DC`. |
| `OAL` | Overall length | `l` | Same as the end mill field |
| `LCF` | Flute length | `l1` | **Unverified.** Common ISO 13399 drill code in vendor catalogs. Annex A is missing from the local copy. |
| `SIG` | Point angle | none | **Unverified**, same reason |

Plain fields without an ISO code: `id`, `type`, `drill_type`, `series`, `standard`.

### 4.2 Assumptions and defaults

| Item | Value | Why |
|---|---|---|
| Shank diameter | `DCONMS = DC` | Parallel shank; the standard gives no separate value. |
| Point angle | 118° by default (configurable) | Not set by the standard. 118° is the common value for HSS twist drills. |
| Drill type | `drill_type: "twist"` | All ISO 235 drills are twist drills. |
| Diameter | Use nominal | Safe: the real drill is never larger (h8). |
| Lengths (`LCF`, `OAL`) | Store the nominal values from the range table | Kept for future rules only: drill selection uses the diameter alone. Because of Table 3 Note 1, a real drill can be slightly shorter, down to the next lower range's value, so a future reach rule must allow for that (see Future considerations in the overview). |

### 4.3 Tool IDs

```
DR-{ST|JB}-D{DC}
```

- `ST`: stub series. `JB`: jobber series.
- `D{DC}`: diameter, with `p` for the decimal point (`D8p5` = 8.5 mm).

Examples: `DR-JB-D8p5`, `DR-ST-D10`, `DR-JB-D3p3`.

## 5. Building library entries

The full standard has 342 sizes (143 stub and 199 jobber), so which diameters and series to include is set in the library build config: for example a diameter range, a series list, and extra sizes such as tap drill sizes.

For each selected diameter and series:

1. Look up `l1` and `l` in the range table for that series (`over < d <= incl`).
2. Skip jobber sizes above 20 mm.
3. Set `drill_type: "twist"`, `DCONMS = DC`, `SIG` from config, `standard: "ISO 235:2016"`.

Example entry:

```json
{
  "id": "DR-JB-D8p5",
  "type": "drill",
  "drill_type": "twist",
  "series": "jobber",
  "DC": 8.5,
  "DCONMS": 8.5,
  "OAL": 117.0,
  "LCF": 75.0,
  "SIG": 118,
  "standard": "ISO 235:2016"
}
```

Checks on the generated library: all dimensions positive, `LCF < OAL`, and unique IDs.
