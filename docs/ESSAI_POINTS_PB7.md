# PB7 point reduction — September 14, 2026

Historical trial performed on a copy of the active document `tests DXF v7`, named `ESSAI reduction points PB7`. The original was not modified. Prior backup: `work/pb7_before_point_trial_20260914.f3d`.

Curve cleanup removed 998 curves and reduced the point count from 1,052 to 956. Point diagnostics then found seven groups of coincident points (eight excess points), using a threshold of 1e-9 cm.

Six line junction points without direct constraints, fixed status, or references were merged at identical coordinates using `SketchPoint.merge`. This operation attaches curves to the retained point. The centers of three concentric circles were kept separate. The only unconnected point was not arbitrarily deleted.

Merge result: **956 → 950 points**, in 1.13 seconds, with no failures. All 938 curves remained valid and their geometric signatures unchanged; the counts of 43 profiles and 76 constraints were preserved. These checks do not prove that all dependencies external to the document were preserved.

An additional search for unprotected vertices between two collinear segments found no exactly collinear candidates. Six vertices would qualify with a local deviation of 0.01 mm, but no approximate simplification was applied.

The **Depth** list displayed under the cursor therefore does not, by itself, prove that multiple points are exactly coincident: distinct nearby points can appear together. In the PB7 copy examined after cleanup, only 15 points had another point within 0.01 mm (the seven groups above).

At the time of this trial, point reduction was a separate experiment; the installed add-in had not yet been changed to automate it. See the 3.0.0 user guide for the released option.

Evidence: `work/pb7_point_merge_result.json`, `work/point_trial_groups.json`, `work/pb7_collinear_point_counts.json`. Saved result: `work/pb7_points_reduced.f3d`.

API used: [SketchPoint.merge](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SketchPoint_merge.htm).
