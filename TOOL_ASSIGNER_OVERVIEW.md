# Tool assigner: project overview

## Purpose

The tool assigner is a rule-based system that picks the best cutting tool for each machinable feature on a part. It reads a description of the solid model and its features, compares each feature against a tool library, and assigns tools that a good machinist would choose. It doesn't just pick a tool that physically fits.

The key idea is that **fitting is not enough**. A tool can be small enough to fit inside a pocket and still be the wrong choice. For example, a cutter that clears the full pocket width in a single pass gives poor wall finish, high tool load and no room for a finishing pass. The system has to apply machining best practices on top of the geometric checks.

The output feeds later stages of the pipeline (toolpath generation and CAM setup), so every assignment has to be explainable and traceable.

The system starts with simple logic and grows step by step. Rules that are planned but not built yet are listed under [Future considerations](#future-considerations).

## Scope

- **Feature types:** slots, pockets and holes only.
- **Tool types:** end mills and drills only.
- **One tool per feature.** No finishing passes and no multi-tool operations.
- **Machine context:** 3-axis milling. Each feature is assumed to be cut straight down from the face it sits on. The metadata gives only a face index, not a direction, so setups are not checked (see [Future considerations](#setups-and-approach-direction)).
- Anything outside this scope (other feature types, tools the library doesn't have) is reported as unsupported. The system never guesses.

## Inputs

### 1. `metadata.json` (part and feature description)

Describes the solid model and its features. An example is in `examples/metadata.json` and is the source of truth for the format. **Its structure is fixed: the system uses only the fields it has.** Read it before writing any parsing code.

- Part level: timestamp, source stock (number of blocks, block dimensions and positions, volume), feature counts, volume, output file. There are no units or material; units default to mm.
- Hole: center, face index, diameter, depth, through.
- Pocket: center, face index, length, width, depth, corner radius, rotation.
- Slot: center, face index, length, width, depth, rotation, capped.
- Features have no ID. The system uses each feature's zero-based position in the `features` list as its ID, so ID 3 is `features[3]`.

### 2. `tool_config.json` (tool library)

Lists the tools available and their specifications. It lives in `tool_library/tool_config.json`, next to the ISO source docs the library will be built from. Today each tool has only `id`, `type` and `diameter`. The library will grow; any extra fields are kept for future rules.

The new library is generated into `tool_library/iso_tools.json` by `python -m tool_assigner.library`. It holds 20 common tools (10 end mills, 10 drills, with lengths and flute counts), picked by ID in `tool_library/build_config.json` from the full ISO 10911 and ISO 235 tables. The assigner doesn't read it yet. See `tool_library/README.md`.

Typical fields to add later:

- **End mills:** diameter, flute length, overall length or reach, number of flutes, end type (flat, ball, bull nose with corner radius), whether it is center cutting, tool material and coating.
- **Drills:** diameter, flute length, point angle, type (twist drill, spot drill, center drill), tool material and coating.

### 3. `legacy/tool_selector.py` (reference only)

An older implementation built for the same purpose. Use it to understand intent and the expected shape of the output. **The new system doesn't need to follow its structure or logic.** Reuse ideas where they're sound and replace them where they aren't.

## Output

A structured result (JSON, plus a readable summary) with one entry per feature that contains:

- The feature ID and type.
- The selected tool.
- Key derived values: feature corner radius vs tool radius, number of radial passes and stepover.
- **The reasoning:** which rules passed, which candidate tools were rejected and why.
- The config defaults the feature relied on.
- Warnings (for example, "tool radius equals corner radius") and errors (for example, "no tool in library can machine this feature").

## How selection should work (high level)

For each feature:

1. **Filter by type.** Holes consider drills. Slots and pockets consider end mills.
2. **Hard constraints (feasibility).** Remove any tool that physically can't make the feature: diameter too large, or tool radius larger than the corner radius.
3. **Best-practice rules.** Penalize tools that would technically work but go against good practice (see the rules below).
4. **Score and rank.** Score the remaining tools and pick the best. As a general preference, choose the **largest tool that satisfies every rule**, because that gives the best rigidity and material removal rate.
5. **Record the reasons** for every decision.

After that, do a **part-level pass**: where two tools score about the same, prefer the one already used on other features to cut down on tool changes. Only tools that passed every hard constraint can be swapped in.

## Machining best-practice rules

These are the rules the system applies today. **All numeric thresholds must live in a config file (`config/rules_config.json`), not hard-coded**, so they can be tuned for different materials and machines. The values below are reasonable starting defaults.

### General (all features)

- **Prefer bigger:** among valid tools, larger diameters score higher.
- **No silent failures:** if no tool passes, report the feature as unmachinable with the blocking reason.

### Corner radius (pockets)

A tool can't make an internal corner smaller than its own radius, so ignoring this produces parts that are out of spec.

- The tool radius (D/2) must be **no larger** than the pocket's corner radius. If it's larger, the tool is rejected.
- Preferred: tool radius at least 10% **smaller** than the corner radius (configurable). This makes the tool cut the corner as an arc instead of wrapping it fully, which avoids chatter, tool load spikes and poor finish. A tool radius above that, including exactly equal to the corner radius, is allowed but penalized in scoring and flagged with a warning.
- Sharp corners (radius 0) can't be made with a rotating tool. Report them as a warning (they need EDM or a design change) and pick the smallest tool that fits the rest of the feature.
- Always record the corner radius values (feature and tool) and the result of the check in the output reasoning.

### Pockets

- **Fit:** tool diameter must be no larger than the pocket's narrower side.
- **Minimum radial passes:** the tool shouldn't clear the pocket width in one pass. With a stepover ratio `s` (fraction of tool diameter, default 0.5), the number of passes across width `W` with tool diameter `D` is about `ceil((W - D) / (s * D)) + 1`. Fewer than a configurable minimum (default 3) is penalized and flagged with a warning.

### Slots

- **No full-width slotting:** tool diameter must be at most 80% of the slot width (configurable). A slot's rounded end has a radius of half its width, so any tool that passes this check also fits the ends.

### Holes

- **Direct drilling:** use a drill whose diameter matches the hole diameter within tolerance (default ±0.05 mm). If no drill matches, report the hole as unmachinable.

## Design expectations

- **Modular structure:** keep parsing (metadata and tool library), feature-specific rules (pocket, slot, hole), scoring and output separate, so new feature types or tool types can be added later.
- **Rules as data:** thresholds and weights come from config, so behavior can be tuned without code changes.
- **Units:** read units from the inputs and normalize internally. Never mix mm and inches.
- **Explainability first:** every selection and rejection has a human-readable reason.
- **Testing:** include unit tests for each rule, plus end-to-end tests using the example `metadata.json` and `tool_config.json`. Cover edge cases such as no valid tool, a tool exactly at a limit, and tiny or sharp corner radii.

## Getting started (for Claude Code)

1. Read `examples/metadata.json`, `tool_library/tool_config.json` and `legacy/tool_selector.py` to learn the real data formats and the old output style.
2. Write down any gaps between these files and this document (missing fields, different names) and ask before assuming.
3. Propose the module layout and the rules config format before implementing.
4. Build feasibility checks first, then best-practice rules, then scoring, then the part-level tool-change optimization.

## Future considerations

Planned rules that are not built yet, kept here so the system can grow step by step. Most need data the tool library doesn't have yet, or a second tool per feature.

### Rigidity and reach

- **Length-to-diameter (L/D) ratio.** L/D is how far the tool sticks out of the holder divided by its diameter. Tool deflection grows with L³/D⁴, so long, thin tools chatter, leave a poor finish, cut tapered walls and break more easily. Suggested thresholds: prefer L/D of 3 or less, allow 3 to 5 with a warning to reduce feeds, and reject or heavily penalize above 5. Not applied yet because the tool library has no length data, and estimating stick-out from feature depth only gives a best case. Revisit when the library includes flute length, reach or stick-out.
- **Reach:** flute length must be at least the cutting depth plus a clearance (for example, 1 mm). Needs flute length in the tool library.
- **Prefer shorter:** among valid tools, shorter stick-out should score higher. Needs tool lengths.

### Tool and workpiece material

- **Material match:** where the library gives tool material or coating, prefer tools suited to the workpiece material (for example, uncoated or ZrN carbide for aluminum, AlTiN-coated for steel). Needs the workpiece material, which `metadata.json` doesn't have, so it would come from config.
- **Flute count:** prefer 2 to 3 flutes for aluminum and other soft, gummy materials (chip evacuation), and 4 or more for steel and harder materials.

### Corner radius

- **Floor corner radius (the fillet where the wall meets the floor):**
  - Floor radius 0 (sharp floor edge): use a **flat end mill**.
  - Floor radius greater than 0: use a **bull nose end mill with a matching corner radius** (within a configurable tolerance) or a **ball end mill** whose radius matches. A flat end mill would leave a sharp edge, and a tool corner radius larger than the feature's would leave extra material.
  - The tool's corner radius must never be larger than the feature's floor radius.
  - Needs tool end type and corner radius in the library. `metadata.json` has no floor radius, so it would come from a config default.
- **Slot ends and corners:** check closed (capped) slot ends against the tool radius like pocket corners, once slots use tools close to their width or slots with internal corners appear.
- **Roughing vs finishing:** the corner radius rule applies strictly to the **finishing** tool. A roughing tool may be larger than the corners allow, as long as it leaves stock that the finishing tool then removes. In that case, assign both tools.
- **Hole bottoms:** a drilled hole has no wall corners, but a blind hole's bottom geometry (cone, flat, or filleted) must match the tool end (drill point vs flat or bull nose end mill).

### Pockets

- **Stepover strategy:** 40 to 60% of diameter for conventional roughing, and 10 to 25% for high-efficiency (adaptive) roughing. Make the strategy configurable.
- **Depth steps:** axial depth per step is limited (for example, up to 1x D for conventional roughing, more for adaptive with light stepover). Deep pockets need several step-downs. Report the number of steps and the axial depth per step.
- **Entry:** closed pockets need a center-cutting tool or a ramp or helical entry. If helical, the pocket must be big enough to fit the helix diameter. Needs a center-cutting field, which the library doesn't store yet. ISO 10911 only requires 2-flute end mills to be center cutting, so default 3 or more flutes to false.
- **Roughing and finishing:** if the corner rule forces a small tool but the pocket is large, rough with a larger tool and finish with the smaller one.

### Slots

- **Open or closed:** closed (capped) slots need center-cutting tools or ramp entry. Open slots can be entered from the side.
- **Preferred width band:** prefer a tool 60 to 80% of the slot width and machine with side passes or trochoidal motion, leaving stock for a finish pass. Today only the 80% upper limit is applied.

### Holes

- **Spot drilling:** if the library has a spot or center drill, add it before drilling to keep the hole position accurate.
- **Depth vs diameter:** depths up to about 3 to 5x D can be drilled normally. From 5x D to 10x D, flag for peck drilling. Above that, flag as deep-hole drilling, which needs special tools.
- **Drill length:** flute length must cover the hole depth plus the drill point length (from the point angle) plus a breakthrough allowance for through holes. ISO 235 (Table 3, Note 1) lets a real drill's flute be shorter than the table value, down to the value of the next smaller diameter range, so use that as the guaranteed minimum. The library already stores drill lengths for this.
- **Blind flat-bottom holes:** a drill leaves a cone at the bottom. If the feature needs a flat bottom, add a flat end mill finishing step.
- **No matching drill:** if no drill fits and the hole is big enough, use helical interpolation with an end mill (tool diameter about 50 to 80% of the hole diameter). Otherwise, drill a pilot hole and open it up. Report it if neither is possible.
- **Tight tolerances:** if the tolerance is tighter than drilling can hold and there is no reamer in the library, drill undersized and finish with an end mill, or report a warning.

### Setups and approach direction

- **Flipping or re-clamping:** a 3-axis tool only cuts straight down, so features on different sides of the part need the part flipped or re-clamped (a new setup). Once each face's direction is known, group features by setup, reduce tool changes per setup in the part-level pass, and check tool reach from that side. Today `face_index` is only a number with no direction, so this can't be done yet.

### Input checks

- **Metadata sanity checks:** warn about values that can't exist, such as a pocket corner radius larger than half the pocket width.
