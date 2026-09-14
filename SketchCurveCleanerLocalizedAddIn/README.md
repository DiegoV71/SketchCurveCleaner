# Sketch Curve Cleaner 3.0.0

Complément Autodesk Fusion pour nettoyer les superpositions dans les esquisses créées dans Fusion et les SVG/DXF importés ou copiés. Auteur : RICHARD Francois. Licence : GPL-3.0-only.

## Utilisation

1. Modifier une esquisse ou la sélectionner dans le navigateur Fusion.
2. Lancer **Nettoyer les superpositions d’esquisse 3.0.0**, dans le panneau Modifier.
3. Cliquer sur **Analyser**, puis lire le bilan.
4. Cliquer sur **Appliquer** pour effectuer le nettoyage. Les réglages modifiés imposent une nouvelle analyse.

Analyser ne crée pas de géométrie et ne supprime rien. Appliquer utilise le plan déjà calculé si les réglages et l’esquisse cible n’ont pas changé. Annuler ferme la commande ; pendant le traitement, l’annulation est prise en compte entre les opérations natives. Une application interrompue peut avoir déjà effectué une partie des suppressions.

## Réglages principaux

| Réglage | Effet |
|---|---|
| Limiter à la sélection | Traiter uniquement les courbes sélectionnées. Désactivé : toute l’esquisse cible. |
| Tolérance | Distance affichée en millimètres, 0,01 mm par défaut. Ce n’est pas une tolérance de simplification des contours. |
| Corriger les chevauchements | Retirer les portions superposées de lignes, en conservant leur support géométrique. Désactivé par défaut. |

La suppression des doublons et des segments entièrement recouverts est automatique. Les chevauchements partiels sont signalés même si leur correction est désactivée.

## Options avancées

- **Courbes fixées** : permet le nettoyage des doublons fixés ; activé par défaut.
- **Courbes projetées/références** : désactivé par défaut. Autoriser cette option peut affecter des relations de projection.
- **Courbes contraintes/cotées** : désactivé par défaut. Autoriser cette option peut supprimer des contraintes ou des cotes avec leurs courbes.
- **Grandes esquisses** : autorise le dépassement du seuil normal de 5 000 courbes/lignes. Le temps de lecture peut être important.
- **Fusionner les points superposés** : désactivé par défaut. Fusionne uniquement des points de lignes aux mêmes coordonnées, dans la limite numérique de 1e-9 cm. Les points directement contraints/cotés, fixés ou référencés sont conservés. Les courbes fixées ou référencées, les centres de cercles, les points isolés et les points internes des splines sont exclus. En sélection limitée, toutes les lignes rattachées au point doivent appartenir à la sélection. Les contraintes des lignes conservées restent attachées à ces lignes. Il n’y a pas de simplification approximative du contour.

La fusion des points revérifie les candidats après suppression des courbes ; certains peuvent avoir déjà disparu et ne sont alors pas fusionnés une seconde fois.

## Comportement du moteur

Les splines ajustées et à points de contrôle sont analysées par leur définition NURBS complète, sans conversion en segments. Une signature arrondie sélectionne des candidats ; une vérification géométrique supplémentaire précède la suppression. Des courbes équivalentes mais décrites par des NURBS différentes peuvent rester distinctes.

Les suppressions sont effectuées par lots de 200. Les échecs sont comptés par entité, sans répétition automatique des suppressions échouées. Les segments de remplacement sont créés avant de retirer leurs sources.

Les doublons initialement protégés sont revérifiés pendant Appliquer si certaines contraintes ont disparu à la suite du nettoyage. Ils ne sont retirés que s’ils sont alors libres de contraintes/cotes et qu’un représentant géométrique identique reste valide. Le complément ne supprime pas explicitement les contraintes pour débloquer ce traitement.

## Limites et performances

Les appels Fusion passent par le fil principal de l’application. Le compteur indique l’avancement, mais un appel natif en cours ne peut pas être interrompu immédiatement. Un dessin dense peut prendre plus d’une minute.

Mesures sur les copies de test utilisées pendant le développement, sur la machine de l’auteur :

| Cas | Résultat | Temps mesuré |
|---|---|---|
| PB7, fusion des points après nettoyage | 956 → 950 points ; 938 courbes et 43 profils conservés | Environ 3 s, analyse et application |

Ces contrôles ne prouvent pas la conservation de toutes les dépendances externes dans tous les documents. Le nettoyage n’assemble pas arbitrairement les points proches, ne simplifie pas les contours courbes et ne reconstruit pas les superpositions partielles de splines ou d’arcs. Des doublons protégés peuvent rester et sont signalés.

## Installation et mise à jour

Voir [INSTALL.md](INSTALL.md). Le numéro 3.0.0 apparaît dans le titre de la commande. Aucun paquet Python supplémentaire n’est nécessaire dans Fusion.

Voir [CHANGELOG.md](CHANGELOG.md) pour les évolutions. Les outils de diagnostic, sauvegardes F3D, archives de conversation et le pré-nettoyeur SVG externe ne font pas partie du paquet de livraison.
