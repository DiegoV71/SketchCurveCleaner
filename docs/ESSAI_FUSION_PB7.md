# Essai direct dans Fusion — tests DXF v4 / pb7

13 septembre 2026. Complément 2.39.0. Mesures ponctuelles sur le poste utilisateur.

## Résultat principal

Le coût dominant sur cette esquisse est la suppression individuelle dans Fusion, et non le calcul du plan. La suppression groupée du même ensemble par l'API `Design.deleteEntities` ramène l'application de **239,711 s à 0,304 s** sur cet essai.

| Mesure | Base 2.39.0, suppression individuelle | Expérience, suppression groupée |
|---|---:|---:|
| Calcul du plan | 2,119 s | 1,601 s |
| Application | 239,711 s | 0,304 s |
| Dont appels de suppression | 194,825 s | 0,303 s |
| Dont progression/événements instrumentés | 44,557 s | Pas de progression intermédiaire |
| Courbes supprimées | 1 005 | 1 005 |
| Courbes restantes | 931 | 931 |
| Profils avant → après | 43 → 43 | 43 → 43 |

Le calcul du plan a aussi été mesuré sur l'original sans mutation : 1,044 s pour les doublons et 1,064 s pour les segments redondants. La variation entre 1,601 et 2,119 s ne démontre pas une optimisation de Test : son moteur est identique dans les deux expériences.

Le ratio d'environ 789 sur Apply n'est pas une promesse générale. La version individuelle est instrumentée et a reçu de courtes sondes de télémétrie pendant l'exécution. La variante groupée n'inclut pas encore une interface de progression/annulation équivalente. Même en excluant le temps de progression, les appels individuels ont pris environ 195 secondes contre 0,303 seconde pour l'appel groupé.

## Protocole et fichiers

- Lecture de l'original, contenant 1 925 lignes, 7 cercles et 4 splines, dont 1 528 courbes fixées.
- Export local du document complet dans `work/tests_DXF_v4_before_audit.f3d`.
- Réimport dans `AUDIT pb7 - copie de travail`, application du moteur inchangé avec progression.
- Nouvelle réimportation du même fichier dans `AUDIT pb7 - suppression groupee`, calcul du même plan et suppression de ses 1 005 cibles par `Design.deleteEntities`.
- Le calcul différé est activé puis restauré dans les deux expériences. Aucun masquage d'affichage n'a été ajouté dans l'expérience groupée.
- Les réglages géométriques sont ceux de `CleanupSettings`. Les sondes appellent directement le moteur : elles ne passent pas par le blocage d'interface des grandes esquisses, qui interdit normalement pb7 avec les limites par défaut.
- Aucune modification du code du complément, installation ni nouvelle version.

Les résultats complets sont dans `work/pb7_baseline.json`, `work/pb7_apply_recovered.json`, `work/pb7_batch_result.json`, `work/pb7_geometry_comparison.json` et `work/pb7_remaining.json`. Les fichiers `.f3d` après essais et les images avant/après sont également conservés dans `work`.

Le pont Fusion360MCP expire ses réponses après 30 secondes sans arrêter l'exécution. La réponse initiale d'Apply est donc un timeout. La télémétrie de la commande toujours en cours a été récupérée sans relancer la suppression. Les scripts de mesure écrivent désormais leurs résultats sur disque pour les futurs essais longs.

## Qualité observée

Les 920 lignes restantes ont les mêmes coordonnées exactes entre les deux méthodes, avec les mêmes états fixé/construction. Aucun nouveau segment ni déplacement de ligne n'a été détecté. Chaque ligne source est représentée par une ligne survivante identique ; aucune perte du tracé linéaire n'est détectée sur ce scénario.

Les sept cercles et quatre splines sont toujours présents. Les tests comparent ici leurs nombres et types, pas leurs définitions géométriques complètes. La conservation de 43 profils et l'examen des vues ne constituent pas à eux seuls une preuve générale de fidélité ou de conservation des contraintes.

Il reste **trois chevauchements partiels collinéaires** après nettoyage :

| Support dans les coordonnées d'esquisse | Longueur de chevauchement |
|---|---:|
| Verticale x ≈ −33,378 mm | 8,2525 mm |
| Verticale x ≈ −17,582 mm | 5,8717 mm |
| Horizontale y ≈ 200,105 mm | 3,2686 mm |

Ces trois cas sont confirmés par une comparaison indépendante des coordonnées des 920 lignes survivantes. Ils ne sont pas des doublons complets : supprimer simplement l'une des deux lignes retirerait une partie utile. Il faut diviser ou reconstruire les portions superposées en préservant les jonctions.

Relancer le moteur après nettoyage ne propose plus rien, y compris en désactivant le mode rapide puis en activant l'analyse des splines. Cela démontre la limite de périmètre du moteur actuel, pas l'absence de chevauchements.

Le plan initial comprend aussi huit lignes non fixées ayant une contrainte géométrique. Le helper actuel ne protège que les dimensions : il faut traiter séparément la conservation des contraintes, même lorsque les coordonnées ne changent pas.

## Suite technique recommandée

1. Intégrer les suppressions groupées avec vérification individuelle des cibles restantes. La valeur True de `deleteEntities` signifie qu'au moins une entité a été supprimée, pas que toutes l'ont été.
2. Choisir et mesurer une taille de lot permettant une annulation entre lots. Un appel API déjà commencé n'est pas annulable par le bouton Python. Conserver le message Undo et la restauration des états dans `finally`.
3. Signaler les chevauchements partiels pendant Test, même si leur correction est désactivée. Développer une correction qui conserve la couverture et les points de jonction ; valider ces trois cas sur une nouvelle copie.
4. Corriger le défaut de collinéarité sur les lignes divergentes reproduit dans l'étude Python et la protection des contraintes.
5. Poursuivre l'optimisation du calcul, mais ne pas lui attribuer les quatre minutes observées ici.

Source officielle de l'opération groupée et de sa valeur de retour : [Autodesk — Design.deleteEntities](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Design_deleteEntities.htm).
