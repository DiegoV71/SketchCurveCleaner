# Historique

## 3.0.0 — 14 septembre 2026

- Interface française/anglaise réduite à trois réglages principaux et cinq options avancées.
- Analyse des doublons de splines par leur définition NURBS complète.
- Vérification géométrique des candidats issus des signatures arrondies.
- Suppression par lots, contrôle des résultats individuels et annulation coopérative.
- Réexamen des doublons dont les contraintes disparaissent pendant l’application.
- Correction conservative des chevauchements partiels de lignes.
- Fusion facultative des points de lignes exactement superposés, sans simplification du contour.
- Mise en cache des coordonnées et identifiants Fusion ; progression moins coûteuse et compteur visible.
- Retrait des anciennes fonctions de prévisualisation inutilisées et de leurs traductions ; documentation du code allégée.
- Installation avec sauvegarde des fichiers existants, paquet limité aux fichiers utiles.

Validation : 26 tests Python publics, essais réels PB7 et essai de chevauchement partiel. Le passage en 3.0.0 n’efface pas la limite de performance de la lecture des grandes esquisses par l’API Fusion. Sans esquisse active ou sélectionnée, le complément ne choisit plus automatiquement la première du document.

## 2.39.0

Version reprise depuis l’archive fournie par l’auteur. Les essais et modifications intermédiaires antérieurs à 3.0.0 sont conservés dans `docs/` du projet et ne décrivent pas nécessairement le comportement de la livraison actuelle.
