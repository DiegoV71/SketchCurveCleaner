# Fusion 360 Sketch Curve Cleaner 3.0.0

Clean overlapping geometry in native Fusion sketches and imported or copied SVG/DXF drawings. Author: RICHARD Francois — GPL-3.0-only.

- [Version 3.0.0 user guide](SketchCurveCleanerLocalizedAddIn/README.md)
- [Installation and rollback](SketchCurveCleanerLocalizedAddIn/INSTALL.md)
- [Changelog](SketchCurveCleanerLocalizedAddIn/CHANGELOG.md)
- [Add-in source code](SketchCurveCleanerLocalizedAddIn/SketchCurveCleanerLocalizedAddIn.py)
- [PB7 point reduction trial](docs/ESSAI_POINTS_PB7.md)

The add-in and its installer are grouped in `SketchCurveCleanerLocalizedAddIn/`. Trial reports in `docs/` are historical records. The 3.0.0 user guide describes the released behavior.

Documentation is in English. The command interface supports English and French according to the language detected in Fusion.

## Development

Run tests outside Fusion: `python -m unittest discover -s tests -v`.

Build the package: `python tools/build_release.py`. The archive and its SHA-256 checksum are written to `dist/`.

Backups, snapshots, diagnostic probes, and raw measurements remain local and are not published. The test using the PB7 snapshot is skipped when that local file is unavailable.
