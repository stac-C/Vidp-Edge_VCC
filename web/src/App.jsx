import { useState, useEffect } from 'react'
import './App.css'

function App() {
  const [apiStatus, setApiStatus] = useState({ text: '…', ok: null })
  const [stats, setStats] = useState({
    edge_connected: false,
    total_events: '…',
    p95: '…',
  })
  const [events, setEvents] = useState([])

  useEffect(() => {
    const host = window.location.hostname || 'localhost'
    const base = `http://${host}:8000`

    async function refresh() {
      try {
        const [sRes, eRes] = await Promise.all([
          fetch(`${base}/stats`),
          fetch(`${base}/events?limit=15`),
        ])
        if (!sRes.ok || !eRes.ok) throw new Error('HTTP error')

        const s = await sRes.json()
        const e = await eRes.json()

        setApiStatus({ text: 'API OK', ok: true })
        setStats({
          edge_connected: Boolean(s.edge_connected),
          total_events: s.total_events ?? 0,
          p95: s.latency_ms?.p95 ?? '—',
        })
        setEvents(Array.isArray(e) ? e : [])
      } catch {
        setApiStatus({ text: 'API injoignable', ok: false })
      }
    }

    refresh()
    const interval = setInterval(refresh, 2000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="dashboard">
      <header>
        <h2 style={{ margin: 0 }}>VidP-Edge — Dashboard</h2>
        <small>Application React (Phase 1 — Lynn Sha)</small>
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
                <td>{x.event_id}</td>
                <td>{x.source}</td>
                <td>{(x.detections || []).map((d) => d.class).join(', ') || '—'}</td>
                <td>{x.latency_ms}</td>
                <td>{x.clip_required ? 'oui' : 'non'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </main>
    </div>
  )
}

export default App
