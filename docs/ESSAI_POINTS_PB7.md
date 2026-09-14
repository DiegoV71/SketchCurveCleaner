# Réduction des points de PB7 — 14 septembre 2026

Essai réalisé sur une copie du document actif `tests DXF v7`, nommée `ESSAI reduction points PB7`. L'original n'a pas été modifié. Sauvegarde préalable : `work/pb7_before_point_trial_20260914.f3d`.

Le nettoyage actuel des courbes a supprimé 998 courbes et fait passer le nombre de points de 1 052 à 956. Le diagnostic des points a ensuite trouvé sept groupes de points superposés (huit points en excès), avec un seuil de 1e-9 cm.

Six points de jonction de lignes sans contraintes directes, fixation ou référence ont été fusionnés par `SketchPoint.merge`, à coordonnées identiques. Cette opération rattache les courbes au point conservé. Les centres de trois cercles concentriques ont été conservés séparément. Le seul point non connecté n'a pas été supprimé arbitrairement.

Résultat de la fusion : **956 → 950 points**, en 1,13 seconde, aucun échec. Les 938 courbes restent valides et leurs signatures géométriques inchangées ; les 43 profils et les 76 contraintes sont conservés en nombre. Ces contrôles ne constituent pas une preuve de conservation de toutes les dépendances externes au document.

La recherche complémentaire de sommets non protégés entre deux segments collinéaires n'a trouvé aucun candidat exactement collinéaire. Six sommets seraient candidats avec une déviation locale de 0,01 mm, mais aucune simplification approximative n'a été appliquée.

La liste « Profondeur » affichée sous le curseur ne prouve donc pas à elle seule une multiplicité de points exactement superposés : des points distincts et proches peuvent être proposés ensemble. Sur la PB7 examinée après nettoyage, seuls 15 points avaient un autre point à moins de 0,01 mm (les sept groupes ci-dessus).

La réduction des points reste un essai séparé ; le complément installé n'a pas été modifié pour l'automatiser.

Preuves : `work/pb7_point_merge_result.json`, `work/point_trial_groups.json`, `work/pb7_collinear_point_counts.json`. Résultat sauvegardé : `work/pb7_points_reduced.f3d`.

API utilisée : [SketchPoint.merge](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/SketchPoint_merge.htm).
