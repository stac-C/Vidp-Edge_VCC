# VidP-Edge : rapport technique

> Version de travail. Chaque **[À COMPLÉTER — nom]** doit être remplacé avant la remise. Tout chiffre doit renvoyer à un fichier brut du dépôt.

## 1. Contexte et objectif
VidP-Edge analyse la vidéo sur un poste local (Edge) et n'envoie au Cloud que les informations utiles. Le système doit continuer à fonctionner quand la liaison WAN est lente ou coupée, puis reprendre l'envoi sans perte ni doublon.

## 2. Équipe et participation
| Membre | Rôle | Travail réalisé | Preuve (commit, PR, fichier) |
|---|---|---|---|
| Claudy | Chef de projet, intégration, API | [À COMPLÉTER — Claudy] | |
| Steve | Vidéo Edge, mesures | [À COMPLÉTER — Steve] | |
| Divane | Buffer, résilience | [À COMPLÉTER — Divane] | |
| Princesse | AWS, Terraform | [À COMPLÉTER — Princesse] | |
| Lynn Sha | Dashboard, documentation | [À COMPLÉTER — Lynn Sha] | |

## 3. Architecture
```
Edge (détection + buffer SQLite + envoi) ──► Toxiproxy (WAN simulé) ──► API Cloud (FastAPI + SQLite) ──► Dashboard React
        └────────────── métriques ──────────► Prometheus ──► Grafana ◄── métriques ──┘
```
- **Edge** : lit la vidéo, détecte le mouvement (OpenCV MOG2), crée un événement et conserve un extrait local.
- **Buffer** : chaque événement est écrit sur disque à l'état `pending`, puis passe à `acked` après la réponse du Cloud.
- **API** : enregistre l'événement une seule fois grâce à `event_id` (201 nouveau, 200 doublon).
- **Dashboard** : état de l'API et de l'Edge, latence p95, liste et détail des événements.

Déploiement AWS : [À COMPLÉTER — Princesse, Claudy : ce qui a réellement été déployé, région, URL publique]

### Vérification du déploiement local
Le 29/12/2026, le projet a été installé depuis le dépôt sur un second poste Windows (Docker Desktop, Git Bash) par Lynn Sha. Les 6 services ont démarré et le test de bout en bout a réussi.

![Six services démarrés et smoke test réussi : 399 événements reçus](captures/docker-smoke-test.jpg)
*Figure 1. `docker compose ps` et `scripts/smoke_test.sh`.*

![Page liste du dashboard](captures/dashboard-liste.jpg)
*Figure 2. Dashboard : état de l'API et de l'Edge, liste des événements.*

![Page détail d'un événement](captures/dashboard-detail.jpg)
*Figure 3. Page détail : informations de l'événement et détections.*

Ces événements sont **factices** (`SOURCE_MODE=synthetic`) : ils valident le circuit Edge → API → dashboard, pas la détection. La latence affichée (p95 = 22 ms) est mesurée sur une seule machine, sans perturbation du réseau ; elle ne représente pas une liaison vers AWS.

## 4. Protocole de mesure
- **Latence** = `t_cloud_ms − t_capture_ms` (de la capture de la première image détectée à l'enregistrement dans le Cloud).
- **Perte** : événement produit par l'Edge mais absent du Cloud après synchronisation.
- **Temps de reprise** : du retour du réseau à un backlog revenu à 2 événements au plus (seuil de `scripts/resilience_check.sh`).
- Machine, version Git et nombre de répétitions : [À COMPLÉTER — Steve]

## 5. Résultats
### 5.1 Détection
| Vidéo | Épisodes détectés / annotés | Précision | Rappel | Volume évité | ms par image analysée |
|---|---|---|---|---|---|
| vid-0002 (témoin vide) | 0 / 0 | sans objet | sans objet | 100 % | 9,57 |
| vid-0003 | 1 / 1 | 1,0 | 1,0 | 64,3 % | 12,72 |
| vid-0004 | 5 / 4 | 0,8 | 1,0 | 84,5 % | 10,91 |

Source : `experiments/results/resultat_vid-*.json`. Le volume évité est calculé sur la taille des fichiers, pas mesuré sur le réseau.

Balayage des réglages (`experiments/results/sweep.csv`) : les réglages par défaut donnent une précision de 0,833 et un rappel de 1,0. Avec `gap_s = 3`, la précision atteint 1,0, mais 4 épisodes sont détectés pour 5 annotés. Interprétation : [À COMPLÉTER — Steve]

### 5.2 Ressources de l'Edge
| Vidéo | CPU moyen (100 % = 1 cœur) | CPU max | Mémoire moyenne | Mémoire max |
|---|---|---|---|---|
| vid-0001 | 24,4 % | 73,6 % | 97,6 Mio | 100,7 Mio |
| vid-0003 | 140,6 % | 238,9 % | 219,3 Mio | 262,3 Mio |
| vid-0004 | 128,8 % | 261,1 % | 245,6 Mio | 264,6 Mio |

Source : `experiments/results/cout_vid-*.csv` (branche `feature/edge-cout`, à fusionner). Mesures hors Docker, premier relevé à 0 % inclus.

### 5.3 Scénarios A à E
| Scénario | p50 | p95 | p99 | Octets WAN | Pertes | Doublons | Reprise |
|---|---|---|---|---|---|---|---|
| A Cloud-only | [À COMPLÉTER — Steve] | | | | | | |
| B Edge-first | [À COMPLÉTER — Steve] | | | | | | |
| C Hybride adaptatif | [À COMPLÉTER — Steve, Divane] | | | | | | |
| D Coupure 2 min (événements retardés) | 62,1 s | 116,9 s | 121,7 s | non mesuré | 0 | 0 | 7 s |
| E Débit 5 ou 10 Mbit/s | [À COMPLÉTER — Divane] | | | | | | |

Le scénario D a été exécuté **une seule fois**, sur un poste local et avec des événements factices ; la feuille de route en prévoit trois. Détail en section 6.

Un scénario non exécuté doit être écrit « non réalisé », avec la raison.

## 6. Résilience et reprise
Un envoi échoué est retenté après 0,5 s, puis le délai double jusqu'à 5 s. L'événement n'est acquitté qu'après la réponse du Cloud.

### Test de coupure de 2 minutes (scénario D)
Essai lancé par Lynn Sha le 29/12/2026 à 11h47 avec `CUT_SECONDS=120 bash scripts/resilience_check.sh`. Le WAN est simulé par Toxiproxy et l'Edge produit 2 événements par seconde.

| Moment | Événements dans le Cloud | Backlog |
|---|---|---|
| Avant la coupure | 2604 | 0 |
| Fin de la coupure | 2605 | 236 |
| Après la reprise (7 s) | 2863 | 2 au plus (seuil du script) |

![Résultat du script et des compteurs](captures/coupure-terminal.jpg)
*Figure 6. Résultat du test, puis compteurs relevés après la reprise.*

![Courbes du backlog et de la latence](captures/coupure-courbes.png)
*Figure 7. Backlog et latence reconstruits à partir des données brutes. Zone grise : du premier événement retardé à la première réception après la coupure.*

![Grafana pendant le test de coupure](captures/coupure-grafana.jpg)
*Figure 8. Le même test vu dans Grafana.*

| Événements | Nombre | p50 | p95 | p99 | Maximum |
|---|---|---|---|---|---|
| Avant la coupure | 2605 | 13 ms | 22 ms | 24 ms | 176 ms |
| Retardés par la coupure (plus de 1 s) | 255 | 62,1 s | 116,9 s | 121,7 s | 122,7 s |
| Après | 508 | 13 ms | 23 ms | 24 ms | 908 ms |

**Analyse**
- **Continuité** : l'Edge a continué à produire des événements pendant toute la coupure.
- **Pertes : 0.** Les 3368 numéros de séquence exportés se suivent sans aucun trou.
- **Doublons : 0.** Le compteur `cloud_duplicates_total` est resté à 0 et tous les `event_id` sont uniques.
- **Reprise** : 7 s selon le script. D'après les données brutes, les 255 événements retardés ont été reçus en 5,7 s.
- **Latence** : elle atteint environ 2 minutes, car les événements attendent le retour du réseau. Ils arrivent en retard, mais dans l'ordre et sans perte.
- **Backlog** : la métrique indique 236, car elle n'est actualisée qu'entre deux tentatives d'envoi. Le maximum reconstruit est de 246.

**Limites** : un seul essai, événements factices, Edge et Cloud sur la même machine, métadonnées seules (pas d'extraits vidéo).

Données brutes : `experiments/results/coupure_2min.csv`. Calculs et courbe : `experiments/analyse_coupure.py` (percentiles au rang le plus proche).

Relecture : [À COMPLÉTER — Divane]

## 7. Observabilité
Prometheus collecte les métriques de l'Edge et de l'API. Le tableau Grafana « VidP-Edge — Phases 1-2 » montre le backlog, l'état du WAN, les événements reçus, la latence p95, les épisodes et la durée de détection.

![Grafana : backlog Edge et connexion WAN](captures/grafana-backlog-wan.jpg)
*Figure 4. Fonctionnement nominal le 29/12/2026 : backlog à 0 et WAN connecté.*

![Grafana : événements reçus par seconde et latence p95](captures/grafana-debit-latence.jpg)
*Figure 5. Environ 2 événements reçus par seconde et latence p95 proche de 24 ms.*

- Le débit de 2 événements par seconde correspond au réglage du générateur (`EVENT_RATE=2`).
- Le dashboard affiche 22 ms et Grafana environ 24 ms : l'API calcule le percentile sur les valeurs exactes, alors que Prometheus l'estime à partir d'intervalles (histogramme).
- Les panneaux « Épisodes » et « Durée de détection » affichent *No data*, car aucune vidéo n'était analysée pendant cet essai.
- Ces courbes montrent un fonctionnement sans perturbation. Le test de coupure est présenté en section 6.

## 8. Sécurité et modèle de menace
En place : `.env`, clés et fichiers `*.tfvars` ignorés par Git ; conteneur de l'API non-root ; bucket S3 décrit dans Terraform avec accès public bloqué et chiffrement.
À signaler : l'API n'a pas d'authentification et la version locale est en HTTP.
Modèle de menace : [À COMPLÉTER — Claudy]

## 9. Limites
- Détection de mouvement seulement : pas de classes d'objets. La « confiance » dépend de la surface en mouvement, ce n'est pas une probabilité.
- Les extraits ne sont pas envoyés au Cloud ; ils ne sont donc pas lisibles dans le dashboard.
- Le Cloud local utilise SQLite, pas PostgreSQL.
- Jeu de test réduit : 5 épisodes séparés, sans scène de nuit ni d'extérieur (`docs/videos.md`).
- En local, Edge et Cloud partagent la même horloge.

## 10. Conclusion
[À COMPLÉTER — tous]
