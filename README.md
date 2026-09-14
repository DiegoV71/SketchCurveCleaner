# Fusion 360 Sketch Curve Cleaner 3.0.0

Nettoyage des esquisses natives Fusion et des SVG/DXF importés ou copiés. Auteur : RICHARD Francois — GPL-3.0-only.

- [Notice de la version 3.0.0](SketchCurveCleanerLocalizedAddIn/README.md)
- [Installation et retour arrière](SketchCurveCleanerLocalizedAddIn/INSTALL.md)
- [Historique des changements](SketchCurveCleanerLocalizedAddIn/CHANGELOG.md)
- [Code du complément](SketchCurveCleanerLocalizedAddIn/SketchCurveCleanerLocalizedAddIn.py)
- [Essai de réduction des points PB7](docs/ESSAI_POINTS_PB7.md)

Le complément et son installateur sont regroupés dans `SketchCurveCleanerLocalizedAddIn/`. Les documents d’essais dans `docs/` sont historiques. La notice 3.0.0 fait référence pour le comportement livré.

## Développement

Tests hors Fusion : `python -m unittest discover -s tests -v`.

Création du paquet : `python tools/build_release.py`. L’archive est produite dans `dist/`, avec une empreinte SHA-256.

Les sauvegardes, captures, sondes de diagnostic et mesures brutes restent locales et ne sont pas publiées. Le test utilisant la capture PB7 est ignoré lorsque ce fichier local est absent.
