import { useState, useEffect } from 'react'
import EventDetail from './EventDetail.jsx'
import { getJson } from './api.js'
import './App.css'

const DETAIL_PREFIX = '#/evenement/'

// L'adresse porte l'identifiant (#/evenement/<event_id>) : le bouton Retour du navigateur fonctionne.
function readSelectedId() {
  const { hash } = window.location
  return hash.startsWith(DETAIL_PREFIX) ? decodeURIComponent(hash.slice(DETAIL_PREFIX.length)) : null
}

function App() {
  const [apiStatus, setApiStatus] = useState({ text: '…', ok: null })
  const [stats, setStats] = useState({
    edge_connected: false,
    total_events: '…',
    p95: '…',
  })
  const [events, setEvents] = useState([])
  const [selectedId, setSelectedId] = useState(readSelectedId)
  const [selectedEvent, setSelectedEvent] = useState(null)

  useEffect(() => {
    const onHashChange = () => setSelectedId(readSelectedId())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  useEffect(() => {
    let refreshInProgress = false

    async function refreshStats() {
      try {
        const s = await getJson('/stats')
        setApiStatus({ text: 'API OK', ok: true })
        setStats({
          edge_connected: Boolean(s.edge_connected),
          total_events: s.total_events ?? 0,
          p95: s.latency_ms?.p95 ?? '—',
        })
      } catch {
        setApiStatus({ text: 'API injoignable', ok: false })
      }
    }

    async function refreshEvents() {
      try {
        const e = await getJson('/events?limit=15')
        setEvents(Array.isArray(e) ? e : [])
      } catch {
        setEvents([])
      }
    }

    async function refresh() {
      if (refreshInProgress) return
      refreshInProgress = true
      await Promise.all([refreshStats(), refreshEvents()])
      refreshInProgress = false
    }

    refresh()
    const interval = setInterval(refresh, 2000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="dashboard">
      <header>
        <h2 style={{ margin: 0 }}>VidP-Edge — Dashboard</h2>
        <small>Événements reçus de l'Edge</small>
      </header>

      <main>
        <div className="cards">
          <div className="card">
            <h3>API Cloud</h3>
            <div className={`big ${apiStatus.ok === true ? 'ok' : apiStatus.ok === false ? 'ko' : ''}`}>
              {apiStatus.text}
            </div>
          </div>

          <div className="card">
            <h3>Edge connecté</h3>
            <div className={`big ${stats.edge_connected ? 'ok' : 'ko'}`}>
              {apiStatus.ok === null ? '…' : stats.edge_connected ? 'Oui' : 'Non'}
            </div>
          </div>

          <div className="card">
            <h3>Événements reçus</h3>
            <div className="big">{stats.total_events}</div>
          </div>

          <div className="card">
            <h3>Latence p95 (ms)</h3>
            <div className="big">{stats.p95}</div>
          </div>
        </div>

        {selectedId ? (
          <EventDetail
            key={selectedId}
            eventId={selectedId}
            initialEvent={selectedEvent?.event_id === selectedId ? selectedEvent : null}
          />
        ) : (
        <table>
          <thead>
            <tr>
              <th>Événement</th>
              <th>Source</th>
              <th>Classes détectées</th>
              <th>Latence (ms)</th>
              <th>Extrait requis</th>
            </tr>
          </thead>
          <tbody>
            {events.map((x) => (
              <tr key={x.event_id}>
                <td>
                  <a
                    href={DETAIL_PREFIX + encodeURIComponent(x.event_id)}
                    onClick={() => setSelectedEvent(x)}
                  >
                    {x.event_id}
                  </a>
                </td>
                <td>{x.source}</td>
                <td>{(x.detections || []).map((d) => d.class).join(', ') || '—'}</td>
                <td>{x.latency_ms}</td>
                <td>{x.clip_required ? 'oui' : 'non'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        )}
      </main>
    </div>
  )
}

export default App
