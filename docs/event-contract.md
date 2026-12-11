# Contrat d'interface Edge ↔ Cloud (v0.2)

Source de vérité : `schemas/event.json`. Toute modification passe par une PR relue par Claudy **et** Divane.

| Champ | Type | Rôle |
|---|---|---|
| `event_id` | chaîne unique | clé de déduplication (Edge buffer **et** Cloud) |
| `video_id`, `source`, `seq` | chaîne, chaîne, entier | origine et ordre |
| `t_capture_ms` | entier (ms, UTC) | **début** de la mesure de latence |
| `t_edge_ms` | entier (ms, UTC) | fin du traitement Edge |
| `detections[]` | liste | `class`, `confidence` (0–1), `bbox` `[x,y,l,h]` |
| `clip_required` | booléen | l'extrait `clip_id` est **sélectionné pour le transfert** (règle : confiance ≥ `CLIP_MIN_CONF`) |
| `clip_id` | chaîne ou null | identifiant de l'extrait **local** associé (présent même si non sélectionné) |

Le Cloud ajoute `t_cloud_ms` à la réception : **latence = t_cloud_ms − t_capture_ms**.

## API
| Route | Comportement |
|---|---|
| `POST /events` | 201 nouveau · 200 doublon (les deux valent accusé de réception) · 422 invalide |
| `GET /events?limit=n` | derniers événements |
| `GET /stats` | total, p50/p95/p99/max (ms), état de connexion de l'Edge |
| `GET /metrics` | métriques Prometheus |

## Métriques Prometheus (noms figés)
Edge : `edge_events_generated_total`, `edge_events_acked_total`, `edge_send_failures_total`, `edge_backlog`, `edge_wan_up`, `edge_send_seconds`.
Cloud : `cloud_events_total`, `cloud_duplicates_total`, `cloud_event_latency_seconds`.

> Limite connue : en phase 1, Edge et Cloud tournent sur la même machine donc partagent la même horloge. Sur AWS, il faudra synchroniser (chrony) ou mesurer côté Edge.

## Changements v0.2 (phase 2)
- Ajout de `clip_id` (optionnel). `event_id` devient déterministe pour les sources vidéo (`<source>-<video>-L<boucle>-E<n°>`).
- `/stats` expose aussi `latency_edge_to_cloud_ms` (t_cloud − t_edge) pour isoler réseau + Cloud du traitement Edge.
- Nouvelles métriques Edge : `edge_frames_read_total`, `edge_frames_analyzed_total`, `edge_episodes_total`, `edge_clips_selected_total`, `edge_clip_bytes_total`, `edge_detect_seconds`.
- Latence mesurée = capture de la **première** image détectée → disponibilité Cloud ; elle contient donc le délai de confirmation (`MIN_FRAMES / PROCESS_FPS`, 0,4 s par défaut).
