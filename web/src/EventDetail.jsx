import { useEffect, useState } from 'react'
import { getJson } from './api.js'

const formatDate = (ms) => new Date(ms).toLocaleString('fr-FR')

// L'API n'a pas de route GET /events/{id} : on cherche dans les 500 derniers événements,
// sauf si la page liste a déjà transmis l'événement.
export default function EventDetail({ eventId, initialEvent }) {
  const [event, setEvent] = useState(initialEvent)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (initialEvent) return
    let active = true
    getJson('/events?limit=500')
      .then((list) => {
        if (!active) return
        const found = list.find((e) => e.event_id === eventId)
        if (found) setEvent(found)
        else setError('Événement introuvable parmi les 500 derniers.')
      })
      .catch(() => active && setError('API injoignable.'))
    return () => {
      active = false
    }
  }, [eventId, initialEvent])

  return (
    <section>
      <p><a href="#/">← Retour à la liste</a></p>
      <h3 className="event-id">{eventId}</h3>
      {error && <p className="ko">{error}</p>}
      {!event && !error && <p>Chargement…</p>}
      {event && (
        <>
          <table>
            <tbody>
              <tr><th>Vidéo</th><td>{event.video_id}</td></tr>
              <tr><th>Source</th><td>{event.source}</td></tr>
              <tr><th>Capturé le</th><td>{formatDate(event.t_capture_ms)}</td></tr>
              <tr><th>Reçu par le Cloud le</th><td>{formatDate(event.t_cloud_ms)}</td></tr>
              <tr><th>Latence</th><td>{event.latency_ms} ms</td></tr>
              <tr><th>Synchronisation</th><td className="ok">Métadonnées reçues par le Cloud</td></tr>
              <tr>
                <th>Extrait vidéo</th>
                <td>
                  {event.clip_required ? 'Sélectionné pour transfert' : 'Non sélectionné'}
                  {event.clip_id && <> ({event.clip_id})</>}
                  <br />
                  <small>Lecture indisponible : les extraits restent sur l'Edge, leur envoi n'est pas encore développé.</small>
                </td>
              </tr>
            </tbody>
          </table>

          <h3>Détections</h3>
          <table>
            <thead>
              <tr><th>Classe</th><th>Confiance</th><th>Position [x, y, largeur, hauteur]</th></tr>
            </thead>
            <tbody>
              {event.detections.map((d, i) => (
                <tr key={i}>
                  <td>{d.class}</td>
                  <td>{Math.round(d.confidence * 100)} %</td>
                  <td>[{d.bbox.join(', ')}]</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  )
}
