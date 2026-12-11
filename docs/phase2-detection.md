# Phase 2 — Détection réelle et sélection des extraits (responsable : Steve)

## Ce que fait le pipeline (`edge/src/vidp_edge/pipeline.py`)
```
vidéo / caméra ─► lecture ─► détecteur (1 image sur N) ─► machine à états ─► événement JSON ─► buffer ─► Cloud
                    │                                         └────────────► extrait MP4 local (avec pré-roll)
                    └─ tampon circulaire (images réduites à 640 px)
```
| Étape | Règle | Paramètre (variable d'env.) |
|---|---|---|
| Échantillonnage | 1 image analysée sur `fps/PROCESS_FPS` | `PROCESS_FPS` (5) |
| Confirmation | `MIN_FRAMES` détections consécutives, sinon bruit | `MIN_FRAMES` (3) |
| Événement | émis **dès la confirmation** (latence minimale) | — |
| Fin d'épisode | aucune détection pendant `GAP_S` (= post-roll) ou durée > `MAX_EPISODE_S` | `GAP_S` (1,5), `MAX_EPISODE_S` (30) |
| Extrait | pré-roll `PRE_ROLL_S` + épisode + post-roll, réduit à `CLIP_WIDTH` px | `PRE_ROLL_S` (2), `CLIP_WIDTH` (640) |
| **Sélection** | `clip_required = vrai` si la confiance maximale à la confirmation ≥ `CLIP_MIN_CONF` | `CLIP_MIN_CONF` (0,75) |

Trois flux distincts : **vidéo source** (reste en local) · **métadonnées** (événement JSON, toujours envoyé) · **extraits sélectionnés** (`clip_required = true`, transférés en phase 4). Les extraits non sélectionnés restent en local.

Le détecteur actuel (`MotionDetector`, soustraction de fond MOG2 en couleur) renvoie la classe `motion`. Sa « confiance » est une **pseudo-confiance fondée sur la surface** du mouvement : ce n'est pas une probabilité (à dire explicitement dans le rapport).

## Identifiants et rejeu
`event_id = <source>-<video>-L<boucle>-E<n°>` est **déterministe** : retraiter la même vidéo redonne les mêmes identifiants, que le Cloud déduplique.

## Outils de mise au point
```bash
cd edge && pip install -r requirements-dev.txt
PYTHONPATH=src python -m vidp_edge.synth ma_video.mp4                 # vidéo de test + vérité terrain (.gt.json)
PYTHONPATH=src python -m vidp_edge.run_video ma_video.mp4 --gt ma_video.gt.json --json resultat.json
PYTHONPATH=src python -m pytest -q                                    # 18 tests
```
Pour le déploiement : déposer des `.mp4` dans `./videos`, puis `SOURCE_MODE=video docker compose up -d --build`.

## Résultats de référence (vidéo synthétique de 40 s, mesurés sur la machine de développement)
| Mesure | Valeur |
|---|---|
| Épisodes détectés / vérité terrain | 4 / 4 (rappel 1,0 ; précision 1,0) |
| Scintillement de 0,2 s (faux positif) | filtré |
| Extraits sélectionnés | 3 sur 4 (l'objet minuscule C reste local : précision de sélection 1,0) |
| Délai de détection (début d'épisode → 1re image détectée) | 0,2 s ; événement émis 0,4 s plus tard (confirmation) |
| Débit de traitement | ≈ 670 images/s, 1,05 ms/image analysée |
| Volume évité | 39,7 % — **vidéo volontairement dense** (≈ 40 % du temps actif) |

⚠️ Ces chiffres valident la **logique** sur une vidéo synthétique. Ils ne prouvent rien sur des vidéos réelles : c'est le travail de Steve (ci-dessous). Le volume évité dépend directement de la part de temps « actif » (une caméra de surveillance réelle est en général bien plus calme).

## Travail de Steve (définition de « terminé » de la phase 2)
1. Réunir **3 à 5 vidéos réelles** (≥ 5 min chacune, scènes différentes : jour/nuit, intérieur/extérieur) ; consigner la source et la licence.
2. **Annoter** les épisodes utiles à la main (fichier `*.gt.json` au même format que `synth.py`) : au moins 10 épisodes au total.
3. Régler `MIN_AREA_RATIO`, `MIN_FRAMES`, `GAP_S`, `CLIP_MIN_CONF` en **balayant** les valeurs et en reportant précision/rappel/volume évité dans un tableau (jamais « au feeling »).
4. Tester une **caméra** : webcam locale en exécutant l'Edge directement sous Windows (`CAMERA_SOURCE=0`, hors Docker), ou caméra IP/téléphone via URL (`CAMERA_SOURCE=http://...`). Non testé ici.
5. Étudier l'option **classes d'objets** (YOLO-nano ONNX via `cv2.dnn`) : même interface que `MotionDetector`. Mesurer le coût CPU avant de l'adopter (décision D7).
6. Fournir les mesures de coût : ms/image, CPU, mémoire (WSS) du conteneur Edge sur 3 vidéos.

Critères d'acceptation : rappel ≥ 0,9 et précision ≥ 0,8 sur les vidéos annotées, résultats reproductibles par `run_video`, tests verts, tableau de réglages dans le rapport.

## Limites connues (à écrire dans le rapport)
- La détection de mouvement ne distingue pas les classes (personne, voiture…) et réagit aux changements de lumière, à la pluie, aux arbres agités.
- Extraits en codec `mp4v` : lisibles dans VLC mais **pas dans un navigateur** (voir D6).
- Les extraits s'accumulent sur le disque Edge : aucune politique de rétention en phase 2 (voir D8).
- Caméra USB non transmise aux conteneurs sous Docker Desktop/Windows.
