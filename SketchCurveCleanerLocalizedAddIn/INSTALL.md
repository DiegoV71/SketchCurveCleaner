# Installation — Sketch Curve Cleaner 3.0.0

## Windows

1. Décompresser le ZIP en conservant le dossier `SketchCurveCleanerLocalizedAddIn`.
2. Dans Fusion, ouvrir **Utilitaires → Scripts et compléments → Compléments**, puis arrêter SketchCurveCleanerLocalizedAddIn s’il est actif.
3. Exécuter `install_to_fusion360.bat` depuis le dossier décompressé. L’installateur sauvegarde les fichiers existants avant de copier les nouveaux ; il ne supprime pas le dossier installé.
4. Revenir dans Fusion et démarrer le complément. Vérifier **3.0.0** dans le titre de sa commande. Activer « Exécuter au démarrage » si souhaité.

Destination : `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\SketchCurveCleanerLocalizedAddIn`.

Sauvegardes de l’installateur : `%APPDATA%\SketchCurveCleaner\backups`.

## Installation manuelle

Copier le fichier Python et le manifeste de même nom, ainsi que LICENSE, README.md et CHANGELOG.md, dans un dossier `SketchCurveCleanerLocalizedAddIn` du répertoire AddIns de Fusion. Arrêter puis redémarrer le complément après une mise à jour. Aucun redémarrage complet de Fusion n’est normalement nécessaire.

Sur macOS, utiliser l’ajout manuel d’un complément dans Scripts et compléments et sélectionner le dossier décompressé. Cette livraison a été validée sous Windows ; l’installateur automatique est réservé à Windows.

## Retour à la version précédente

Arrêter le complément, restaurer ses fichiers Python et manifeste depuis la sauvegarde, puis le redémarrer. Les données d’esquisse ne sont pas incluses dans la sauvegarde de l’installateur.

## Désinstallation

Arrêter le complément puis utiliser `uninstall_from_fusion360.bat` sous Windows, ou supprimer manuellement son dossier AddIns. Les documents Fusion ne sont pas supprimés.
