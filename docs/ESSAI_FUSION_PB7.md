# Native Fusion trial — tests DXF v4 / pb7

September 13, 2026. Add-in 2.39.0. Measurements on the user's workstation. This is a historical report; it does not describe all changes in version 3.0.0.

## Main result

Individual deletion in Fusion dominated the cost for this sketch, rather than plan computation. Deleting the same set in bulk through `Design.deleteEntities` reduced application time from **239.711 s to 0.304 s** in this trial.

| Measurement | Baseline 2.39.0, individual deletion | Experiment, bulk deletion |
|---|---:|---:|
| Plan computation | 2.119 s | 1.601 s |
| Application | 239.711 s | 0.304 s |
| Deletion calls | 194.825 s | 0.303 s |
| Instrumented progress/events | 44.557 s | No intermediate progress |
| Curves deleted | 1,005 | 1,005 |
| Curves remaining | 931 | 931 |
| Profiles before → after | 43 → 43 | 43 → 43 |

Plan computation was also measured on the original without modification: 1.044 s for duplicates and 1.064 s for redundant segments. The variation between 1.601 and 2.119 s does not demonstrate a Test optimization: both experiments used the same engine.

The approximately 789-fold Apply speedup is not a general promise. The individual-deletion version was instrumented and received brief telemetry probes during execution. The bulk variant did not yet include equivalent progress/cancellation controls. Even excluding progress time, individual calls took about 195 seconds versus 0.303 seconds for the bulk call.

## Procedure and files

- Read the original: 1,925 lines, seven circles, and four splines, including 1,528 fixed curves.
- Export the entire document locally to `work/tests_DXF_v4_before_audit.f3d`.
- Reimport as `AUDIT pb7 - copie de travail` and apply the unchanged engine with progress enabled.
- Reimport the same file as `AUDIT pb7 - suppression groupee`, compute the same plan, and delete its 1,005 targets through `Design.deleteEntities`.
- Enable deferred computation and restore it in both experiments. No display hiding was added to the bulk experiment.
- Use the geometric settings from `CleanupSettings`. The probes call the engine directly, bypassing the interface's large-sketch guard, which normally blocks pb7 under the default limits of that version.
- No add-in code changes, installation, or new version were involved in this trial.

Full results are kept locally in `work/pb7_baseline.json`, `work/pb7_apply_recovered.json`, `work/pb7_batch_result.json`, `work/pb7_geometry_comparison.json`, and `work/pb7_remaining.json`. Post-trial F3D files and before/after images are also kept in `work/`.

The Fusion360MCP bridge times out responses after 30 seconds without stopping execution. The initial Apply response was therefore a timeout. Telemetry from the running command was recovered without repeating the deletion. Measurement scripts now write results to disk for future long trials.

## Observed quality

The 920 remaining lines had exactly matching coordinates and fixed/construction states across both methods. No new segments or line movements were detected. Each source line was represented by an identical surviving line; no loss of line coverage was detected in this scenario.

The seven circles and four splines remained. These checks compared their counts and types, not their full geometric definitions. Preserving 43 profiles and inspecting the views do not, by themselves, prove general geometric fidelity or constraint preservation.

**Three partial collinear overlaps** remained after cleanup:

| Support in sketch coordinates | Overlap length |
|---|---:|
| Vertical x ≈ −33.378 mm | 8.2525 mm |
| Vertical x ≈ −17.582 mm | 5.8717 mm |
| Horizontal y ≈ 200.105 mm | 3.2686 mm |

An independent comparison of the coordinates of the 920 surviving lines confirmed these cases. They were not complete duplicates: simply deleting either line would remove useful geometry. The overlapping portions needed splitting or reconstruction while preserving junctions.

Rerunning the engine after cleanup proposed no further changes, even after disabling fast mode and enabling spline analysis. This demonstrated the scope limitation of the engine at that time, rather than the absence of overlaps.

The initial plan also included eight nonfixed lines with geometric constraints. The helper in that version protected only dimensions: constraint preservation needed separate handling even when coordinates did not change.

## Technical follow-up recommended at the time

1. Integrate bulk deletion with individual checks of remaining targets. A True result from `deleteEntities` means that at least one entity was deleted, not that all targets were deleted.
2. Choose and measure a batch size allowing cancellation between batches. A native API call already in progress cannot be cancelled by the Python button. Retain the Undo message and restore states in `finally`.
3. Report partial overlaps during Test even when correction is disabled. Develop a correction preserving coverage and junction points, and validate these three cases on another copy.
4. Fix the collinearity error for diverging lines reproduced in the Python study, and fix constraint protection.
5. Continue optimizing computation without attributing the four minutes observed here to it.

Official reference for bulk deletion and its return value: [Autodesk — Design.deleteEntities](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Design_deleteEntities.htm).
