# Tool assigner: project overview

## Purpose

The tool assigner is a rule-based system that picks the best cutting tool for each machinable feature on a part. It reads a description of the solid model and its features, compares each feature against a tool library, and assigns tools that a good machinist would choose. It doesn't just pick a tool that physically fits.

The key idea is that **fitting is not enough**. A tool can be small enough to fit inside a pocket and still be the wrong choice. For example, a cutter that clears the full pocket width in a single pass gives poor wall finish, high tool load and no room for a finishing pass. The system has to apply machining best practices on top of the geometric checks.

The output feeds later stages of the pipeline (toolpath generation and CAM setup), so every assignment has to be explainable and traceable.

## Scope

- **Feature types:** slots, pockets and holes only.
- **Tool types:** end mills and drills only.
- **Machine context:** 3-axis milling. Features are machined from a single direction given in the metadata.
- Anything outside this scope (other feature types, tools the library doesn't have) is reported as unsupported. The system never guesses.

## Inputs

### 1. `metadata.json` (part and feature description)

Describes the solid model and its features. An example file is in the repo and is the source of truth for the format. **Read it before writing any parsing code.** Expected content includes:

- Part-level info: stock/part dimensions, material, units.
- Per feature: ID, type (slot, pocket, hole), dimensions (width, length, depth, diameter), corner and floor radii, through or blind, open or closed (for slots), position and orientation, and tolerance or surface finish, if given.

### 2. `tool_config.json` (tool library)

Lists the tools available and their specifications. Again, check the actual file for the format. Typical fields:

- **End mills:** diameter, flute length, overall length or reach, number of flutes, end type (flat, ball, bull nose with corner radius), whether it is center cutting, tool material and coating.
- **Drills:** diameter, flute length, point angle, type (twist drill, spot drill, center drill), tool material and coating.

### 3. `tool_selector.py` (reference only)

An older implementation built for the same purpose. Use it to understand intent and the expected shape of the output. **The new system doesn't need to follow its structure or logic.** Reuse ideas where they're sound and replace them where they aren't.

## Output

A structured result (JSON, plus a readable summary) with one entry per feature that contains:

- The feature ID and type.
- The selected tool or tools, split by operation where relevant (for example, spot drill then drill, or rough then finish).
- Key derived values: feature corner radii vs tool radius and tool corner radius, number of radial passes, number of depth steps, stepover, axial depth per step, length-to-diameter ratio.
- **The reasoning:** which rules passed, which candidate tools were rejected and why.
- Warnings (for example, "long reach, reduce feeds") and errors (for example, "no tool in library can machine this feature").

## How selection should work (high level)

For each feature:

1. **Filter by type.** Holes consider drills first, with end mills as a fallback (interpolation, flat-bottom holes). Slots and pockets consider end mills.
2. **Hard constraints (feasibility).** Remove any tool that physically can't make the feature. Examples: diameter too large, flute length or reach too short for the depth, wrong end geometry for the floor, not center cutting when plunging is required.
3. **Best-practice rules.** Remove or penalize tools that would technically work but go against good practice (see the rules below).
4. **Score and rank.** Score the remaining tools and pick the best. As a general preference, choose the **largest, shortest, most rigid tool that satisfies every rule**, because that gives the best rigidity and material removal rate.
5. **Plan the operations.** If one tool can't do everything (for example, a large tool for roughing but a smaller one needed for tight corners), assign a roughing tool and a finishing tool.
6. **Record the reasons** for every decision.

After that, do a **part-level pass**: where two tools score about the same, prefer the one already used on other features to cut down on tool changes.

## Machining best-practice rules

These are the general rules the system should apply. **All numeric thresholds must live in a config file (for example, `rules_config.json`), not hard-coded**, so they can be tuned for different materials and machines. The values below are reasonable starting defaults.

### General (all features)

- **Reach and rigidity:** flute length must be at least the cutting depth plus a clearance (for example, 1 mm). Prefer a length-to-diameter (L/D) ratio of 3 or less. Between 3 and 5, allow it with a warning. Above 5, penalize heavily or reject.
- **Prefer bigger and shorter:** among valid tools, larger diameters and shorter stick-out score higher.
- **Material match:** where the library gives tool material or coating, prefer tools suited to the workpiece material (for example, uncoated or ZrN carbide for aluminum, AlTiN-coated for steel).
- **Flute count:** prefer 2 to 3 flutes for aluminum and other soft, gummy materials (chip evacuation), and 4 or more for steel and harder materials.
- **No silent failures:** if no tool passes, report the feature as unmachinable with the blocking reason.

### Corner radius (applies to every feature, must always be checked)

Corner radii are a hard requirement in tool selection. A tool can't make an internal corner smaller than its own radius, so ignoring this produces parts that are out of spec. The system must check two kinds of corner radius on every feature:

- **Wall corner radius (vertical internal corners, seen from above):** in pockets, closed slots and slot ends.
  - The tool radius (D/2) must be **no larger** than the smallest internal wall corner radius of the feature. If it's larger, the tool can't be used to finish that feature.
  - Preferred: tool radius about 10 to 20% **smaller** than the corner radius (configurable). This makes the tool cut the corner as an arc instead of wrapping it fully, which avoids chatter, tool load spikes and poor finish.
  - A tool radius exactly equal to the corner radius is allowed but should be penalized in scoring and flagged with a warning.
  - Sharp corners (radius 0 or missing) can't be made with a rotating tool. Report them as a warning (they need EDM or a design change) and pick the smallest suitable tool for the rest of the feature.
- **Floor corner radius (the fillet where the wall meets the floor):**
  - Floor radius 0 (sharp floor edge): use a **flat end mill**.
  - Floor radius greater than 0: use a **bull nose end mill with a matching corner radius** (within a configurable tolerance) or a **ball end mill** whose radius matches. A flat end mill would leave a sharp edge, and a tool corner radius larger than the feature's would leave extra material.
  - The tool's corner radius must never be larger than the feature's floor radius.
- **Roughing vs finishing:** the corner radius rule applies strictly to the **finishing** tool. A roughing tool may be larger than the corners allow, as long as it leaves stock that the finishing tool then removes. In that case, assign both tools.
- **Holes:** a drilled hole has no wall corners, but a blind hole's bottom geometry (cone, flat, or filleted) must match the tool end (drill point vs flat or bull nose end mill).
- Always record the corner radius values (feature and tool) and the result of the check in the output reasoning.

### Pockets

- **Corner radius:** apply the corner radius rules above to all internal wall corners and to the floor fillet.
- **Minimum radial passes:** the tool shouldn't clear the pocket width in one pass. With a stepover ratio `s` (fraction of tool diameter), the number of passes across width `W` with tool diameter `D` is about `ceil((W - D) / (s * D)) + 1`. This must be at least a configurable minimum (default 3).
- **Stepover:** default 40 to 60% of diameter for conventional roughing, and 10 to 25% for high-efficiency (adaptive) roughing. Make the strategy configurable.
- **Depth steps:** axial depth per step is limited (for example, up to 1x D for conventional roughing, more for adaptive with light stepover). Deep pockets need several step-downs.
- **Entry:** closed pockets need a center-cutting tool or a ramp or helical entry. If helical, the pocket must be big enough to fit the helix diameter.
- **Floor:** flat floors use flat end mills. Floor fillets need a bull nose or ball end mill with a matching corner radius.
- **Roughing and finishing:** if the corner rule forces a small tool but the pocket is large, rough with a larger tool and finish with the smaller one.

### Slots

- **Open or closed:** closed slots need center-cutting tools or ramp entry. Open slots can be entered from the side.
- **Full-width slotting:** using a tool equal to the slot width is acceptable only when the width matches a library diameter and the tolerance allows it. Full slotting means 100% radial engagement, so limit the axial depth per pass (for example, 0.5x D to 1x D) and prefer fewer flutes for chip evacuation.
- **Undersized tool:** for tight tolerances, better wall finish or widths that don't match a standard size, choose a tool smaller than the width (for example, 60 to 80% of it) and machine with side passes or trochoidal motion, leaving stock for a finish pass.
- **Slot ends and corners:** with a full-width tool, the end radius equals the tool radius. Check that this matches the feature's end geometry. For any slot with internal corners or a floor fillet, apply the corner radius rules above.

### Holes

- **Direct drilling:** prefer a drill whose diameter exactly matches the hole diameter, within tolerance.
- **Spot drilling:** if the library has a spot or center drill, add it before drilling to keep the hole position accurate.
- **Depth vs diameter:** depths up to about 3 to 5x D can be drilled normally. From 5x D to 10x D, flag for peck drilling. Above that, flag as deep-hole drilling, which needs special tools.
- **Drill length:** flute length must cover the hole depth plus the drill point length (from the point angle) plus a breakthrough allowance for through holes.
- **Blind flat-bottom holes:** a drill leaves a cone at the bottom. If the feature needs a flat bottom, add a flat end mill finishing step.
- **No matching drill:** if no drill fits and the hole is big enough, use helical interpolation with an end mill (tool diameter about 50 to 80% of the hole diameter). Otherwise, drill a pilot hole and open it up. Report it if neither is possible.
- **Tight tolerances:** if the tolerance is tighter than drilling can hold and there is no reamer in the library, drill undersized and finish with an end mill, or report a warning.

## Design expectations

- **Modular structure:** keep parsing (metadata and tool library), feature-specific rules (pocket, slot, hole), scoring and output separate, so new feature types or tool types can be added later.
- **Rules as data:** thresholds and weights come from config, so behavior can be tuned without code changes.
- **Units:** read units from the inputs and normalize internally. Never mix mm and inches.
- **Explainability first:** every selection and rejection has a human-readable reason.
- **Testing:** include unit tests for each rule, plus end-to-end tests using the example `metadata.json` and `tool_config.json`. Cover edge cases such as no valid tool, a tool exactly at a limit, very deep features and tiny corner radii.

## Getting started (for Claude Code)

1. Read `metadata.json`, `tool_config.json` and `tool_selector.py` to learn the real data formats and the old output style.
2. Write down any gaps between these files and this document (missing fields, different names) and ask before assuming.
3. Propose the module layout and the rules config format before implementing.
4. Build feasibility checks first, then best-practice rules, then scoring, then the part-level tool-change optimization.
