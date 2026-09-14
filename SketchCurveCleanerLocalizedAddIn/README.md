# Sketch Curve Cleaner 3.0.0

An Autodesk Fusion add-in for cleaning overlapping geometry in native sketches and imported or copied SVG/DXF drawings. Author: RICHARD Francois. License: GPL-3.0-only.

## Usage

1. Edit a sketch or select it in the Fusion browser.
2. Run **Clean Sketch Overlaps 3.0.0** from the Modify panel.
3. Click **Analyze** and read the results.
4. Click **Apply** to perform the cleanup. Changing settings requires a new analysis.

Analyze neither creates nor deletes geometry. Apply uses the previously computed plan if the settings and target sketch have not changed. Cancel closes the command; during processing, cancellation takes effect between native operations. An interrupted cleanup may already have performed some deletions.

The command interface supports English and French according to the language detected in Fusion. The labels below refer to the English interface.

## Main settings

| Setting | Effect |
|---|---|
| Selection only | Process only selected curves. When disabled, process the entire target sketch. |
| Tolerance | Distance displayed in millimeters; default: 0.01 mm. This is not a contour simplification tolerance. |
| Correct partial overlaps | Remove overlapping portions of straight lines while keeping them on their original geometric support. Disabled by default. |

Duplicate removal and deletion of fully covered line segments are automatic. Partial overlaps are reported even when correction is disabled.

## Advanced options

- **Clean fixed curves too**: allow cleanup of fixed duplicates; enabled by default.
- **Projected curves**: disabled by default. Enabling this option may affect projection relationships.
- **Constrained/dimensioned curves**: disabled by default. Enabling this option may delete constraints or dimensions together with their curves.
- **Large sketches**: allow processing beyond the normal limit of 5,000 curves/lines. Reading the geometry may take considerable time.
- **Merge coincident line points**: disabled by default. Merge only line points at the same coordinates, within a numerical threshold of 1e-9 cm. Points with direct constraints, dimensions, fixed status, or references are preserved. Fixed or referenced curves, circle centers, isolated points, and internal spline points are excluded. With Selection only enabled, every line attached to a point must belong to the selection. Constraints on retained lines stay attached to those lines. No approximate contour simplification is performed.

Point merging rechecks candidates after curve deletion. Candidates that have already disappeared are not merged again.

## Cleanup behavior

Fit-point and control-point splines are compared using their complete NURBS definitions, without conversion into segments. Rounded signatures identify candidates; an additional geometry check precedes deletion. Equivalent curves with different NURBS representations may remain separate.

Deletions run in batches of 200. Failures are counted per entity, without automatically retrying failed deletions. Replacement segments are created before their sources are removed.

Initially protected duplicates are rechecked during Apply if constraints disappear as a result of cleanup. They are removed only when no constraints or dimensions remain and an identical geometric representative is still valid. The add-in does not explicitly delete constraints to enable this processing.

## Limitations and performance

Fusion API calls run on the application's main thread. The counter shows progress, but a native call already in progress cannot be interrupted immediately. A dense drawing can take more than a minute.

Measurements from development test copies on the author's machine:

| Case | Result | Measured time |
|---|---|---|
| PB7, point merging after curve cleanup | 956 → 950 points; 938 curves and 43 profiles retained | About 3 s, analysis and application |

These checks do not prove that all external dependencies are preserved in every document. Cleanup does not arbitrarily join nearby points, simplify curved contours, or reconstruct partial overlaps of splines or arcs. Protected duplicates may remain and are reported.

## Installation and updates

See [INSTALL.md](INSTALL.md). Version 3.0.0 appears in the command title. No additional Python packages are required inside Fusion.

See [CHANGELOG.md](CHANGELOG.md) for changes. Diagnostic tools, F3D backups, conversation archives, and the external SVG pre-cleaner are not included in the release package.
