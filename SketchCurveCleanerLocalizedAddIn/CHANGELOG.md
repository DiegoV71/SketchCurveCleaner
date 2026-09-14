# Changelog

## 3.0.0 — September 14, 2026

- Simplified English/French interface with three main settings and five advanced options.
- Spline duplicate analysis using complete NURBS definitions.
- Geometry verification of candidates identified by rounded signatures.
- Batch deletion, individual result checks, and cooperative cancellation.
- Rechecking of duplicates whose constraints disappear during application.
- Conservative correction of partial straight-line overlaps.
- Optional merging of exactly coincident line points, without contour simplification.
- Cached coordinates and Fusion identifiers; less expensive progress updates and a visible counter.
- Removal of unused preview functions and translations; streamlined code documentation.
- Installation with backups of existing files and a package containing only the required files.

Validation: 26 public Python tests, native Fusion trials with PB7, and a partial-overlap trial. Version 3.0.0 does not eliminate the cost of reading large sketches through the Fusion API. Without an active or selected sketch, the add-in no longer automatically chooses the first sketch in the document.

## 2.39.0

Version restored from the archive supplied by the author. Earlier trials and intermediate changes recorded in the project's `docs/` folder do not necessarily describe the current release.
