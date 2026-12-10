# Contrat d'interface Edge ↔ Cloud (v0.1)

Source de vérité : `schemas/event.json`. Toute modification passe par une PR relue par Claudy **et** Divane.

| Champ | Type | Rôle |
|---|---|---|
| `event_id` | chaîne unique | clé de déduplication (Edge buffer **et** Cloud) |
| `video_id`, `source`, `seq` | chaîne, chaîne, entier | origine et ordre |
| `t_capture_ms` | entier (ms, UTC) | **début** de la mesure de latence |
| `t_edge_ms` | entier (ms, UTC) | fin du traitement Edge |
| `detections[]` | liste | `class`, `confidence` (0–1), `bbox` `[x,y,l,h]` |
| `clip_required` | booléen | un extrait vidéo doit aussi être transféré (phase 4+) |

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
