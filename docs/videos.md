# Jeu de vidéos de test (phase 2, responsable : Steve)

Les vidéos restent en local (`videos/` est ignoré par Git). Ce fichier décrit leur contenu
et la façon dont la vérité terrain a été produite.

## 1. Caractéristiques

Mesures faites avec `python -m vidp_edge.video_probe` (images lues = images déclarées pour les 4 vidéos).

| id | Fichier | Source | Durée | Résolution | Images/s | Images | Poids |
|----|---------|--------|-------|------------|----------|--------|-------|
| vid-0001 | vid-0001.avi | Exemple `vtest.avi` du dépôt OpenCV (caméra fixe, piétons) | 79,5 s | 768×576 | 10,0 | 795 | 8,1 Mo |
| vid-0002 | vid-0002.mp4 | Filmée par l'équipe (téléphone), pièce vide | 7,27 s | 720×1280 (portrait) | 26,13 | 190 | 8,8 Mo |
| vid-0003 | vid-0003.mp4 | Filmée par l'équipe (téléphone), un passage | 6,93 s | 720×1280 (portrait) | 26,11 | 181 | 8,4 Mo |
| vid-0004 | vid-0004.mp4 | Filmée par l'équipe (téléphone posé, immobile), 4 passages + 1 piège | 36,3 s | 720×1280 (portrait) | 25,43 | 923 | 42,1 Mo |

Licence de `vid-0001` : fichier d'exemple fourni dans le dépôt OpenCV (à citer comme source ; licence exacte à vérifier avant diffusion).
Les vidéos filmées par l'équipe n'ont pas de contrainte de licence.

## 2. Contenu et vérité terrain

Annotations dans `experiments/ground_truth/<id>.gt.json` (même format que `synth.py`).

| id | Épisodes annotés | Détail | Rôle dans le test |
|----|------------------|--------|-------------------|
| vid-0001 | 1 (continu) | des piétons en mouvement du début à la fin (0,0 s à 79,5 s) | scène difficile, **exclue du balayage** (fichier `.gt.json.off`) |
| vid-0002 | 0 | aucune activité | test témoin : aucune fausse alerte attendue |
| vid-0003 | 1 | passage de 1,7 s à 5,5 s | cas simple |
| vid-0004 | 4 | passages à 4–6 s, 12–14 s, 21–23 s, 28–32 s ; piège : lumière éteinte à 17 s, rallumée à 18 s | cas avec fausse alerte possible |

Total : **5 épisodes annotés séparés** (vid-0003 et vid-0004), plus 1 piège et 1 scène continue.

## 3. Méthode d'annotation

- Annotation **manuelle**, en regardant chaque vidéo dans VLC, indépendamment des résultats du programme.
- Règle : le début d'un épisode est la **première apparition visible** de la personne ; la fin est sa **sortie complète** de l'image.
- Précision à environ 0,5 s ; l'outil d'évaluation applique la même tolérance (`tol_s = 0,5`).
- Les pièges (lumière) sont notés dans `distractors` : l'outil d'évaluation ne les lit pas, mais le détecteur qui les signale compte comme fausse alerte.

## 4. Limites de ce jeu de test (à reprendre dans le rapport)

- **Petit** : 5 épisodes séparés, alors que la consigne en demande au moins 10 ; 4 vidéos pour un total d'environ 2 min 10 s, alors que la consigne demande des vidéos d'au moins 5 min.
- **Peu varié** : pas de scène de nuit ni d'extérieur ; un seul type de piège (lumière).
- **vid-0001** est une scène continue : elle ne permet pas de mesurer précision et rappel.
- Les résultats valident la logique du pipeline sur ces vidéos ; ils ne se généralisent pas à une caméra de surveillance réelle.
