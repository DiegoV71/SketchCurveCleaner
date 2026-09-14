# Livraison 3.0.0 — 14 septembre 2026

La version 3.0.0 est installée et son module existant rechargé dans Fusion. Le manifeste, le titre de commande et le code affichent tous 3.0.0. L'identifiant interne de commande reste inchangé afin de préserver son intégration dans Fusion.

## Vérifications

- 26 tests Python publics réussis.
- PB7 originale, pipeline complet avec fusion des points activée : 1 936 → 938 courbes ; 1 052 → 950 points, dont six fusions explicites de points. 43 profils conservés, aucun changement de signature des courbes survivantes, aucun échec. Analyse 1,84 s, application 4,72 s. Nouvelle analyse : aucun doublon supprimable ni point à fusionner.
- La fusion des points reste facultative, désactivée par défaut. Elle exclut les centres, points isolés, points de splines et points directement protégés. Elle ne simplifie pas les contours.
- ZIP relu intégralement, neuf fichiers présents, aucun fichier de diagnostic ni document utilisateur. Empreinte SHA-256 fournie à côté de l'archive.

Les limites de performance des esquisses denses sont maintenues dans la notice. Les comptes rendus antérieurs restent des documents historiques.

## Maintenance

Onze fonctions inutilisées retirées, suppression des actions de prévisualisation devenues inutiles, traductions actives révisées et documentation du code allégée. Sans sélection ou esquisse en cours d'édition, la commande ne choisit plus arbitrairement la première esquisse. Les handlers propres à chaque commande sont libérés à sa fermeture.

L'installateur sauvegarde les fichiers existants et vérifie les copies. Les sauvegardes sont conservées dans `%APPDATA%/SketchCurveCleaner/backups/`, dans un sous-dossier horodaté.

## Preuves locales

Les preuves de validation sont conservées localement dans `work/`. Les essais ont été effectués dans des copies ; les documents originaux n'ont pas été nettoyés automatiquement pendant la livraison.

Archive : `dist/SketchCurveCleaner_3.0.0.zip`.
