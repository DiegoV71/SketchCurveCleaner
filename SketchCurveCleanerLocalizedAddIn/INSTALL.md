# Installation — Sketch Curve Cleaner 3.0.0

## Windows

1. Extract the ZIP, keeping the `SketchCurveCleanerLocalizedAddIn` folder.
2. In Fusion, open **Utilities → Scripts and Add-Ins → Add-Ins** and stop SketchCurveCleanerLocalizedAddIn if it is running.
3. Run `install_to_fusion360.bat` from the extracted folder. The installer backs up existing files before copying the new ones; it does not delete the installed folder.
4. Return to Fusion and start the add-in. Check that **3.0.0** appears in its command title. Enable **Run on Startup** if desired.

Destination: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\SketchCurveCleanerLocalizedAddIn`.

Installer backups: `%APPDATA%\SketchCurveCleaner\backups`.

## Manual installation

Copy the Python file and matching manifest, together with LICENSE, README.md, and CHANGELOG.md, into a `SketchCurveCleanerLocalizedAddIn` folder in Fusion's AddIns directory. Stop and restart the add-in after an update. A full Fusion restart is normally unnecessary.

On macOS, manually add an add-in in Scripts and Add-Ins and select the extracted folder. This release was validated on Windows; the automatic installer is Windows-only.

## Rollback

Stop the add-in, restore its Python file and manifest from the backup, and start it again. The installer backup does not include sketch data.

## Uninstallation

Stop the add-in, then run `uninstall_from_fusion360.bat` on Windows or manually remove its AddIns folder. Fusion documents are not deleted.
