# Release 3.0.0 — September 14, 2026

Version 3.0.0 was installed and its existing module reloaded in Fusion. The manifest, command title, and code all report 3.0.0. The internal command identifier is unchanged to preserve its integration in Fusion.

## Verification

- 26 public Python tests passed.
- Copy of the original PB7, complete pipeline with point merging enabled: 1,936 → 938 curves; 1,052 → 950 points, including six explicit point merges. All 43 profiles retained, no changes to surviving curve signatures, and no failures. Analysis: 1.84 s; application: 4.72 s. A subsequent analysis found no deletable duplicates or points to merge.
- Point merging remains optional and disabled by default. It excludes centers, isolated points, spline points, and directly protected points. It does not simplify contours.
- ZIP contents fully checked: nine files, no diagnostics or user documents. A SHA-256 checksum is provided alongside the archive.

The user guide retains the performance limitations for dense sketches. Earlier reports remain historical records.

## Maintenance

Eleven unused functions were removed, obsolete preview actions eliminated, active translations revised, and code documentation streamlined. Without a selection or a sketch being edited, the command no longer arbitrarily selects the first sketch. Command-specific event handlers are released when the command closes.

The installer backs up existing files and verifies the copies. Backups are stored in a timestamped subfolder under `%APPDATA%/SketchCurveCleaner/backups/`.

## Local evidence

Validation evidence is kept locally in `work/`. Trials were performed on copies; original documents were not automatically cleaned during release validation.

Archive: `dist/SketchCurveCleaner_3.0.0.zip`.
