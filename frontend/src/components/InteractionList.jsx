import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchInteractionById, fetchInteractions, newInteraction } from '../features/interactionSlice'

export default function InteractionList() {
  const dispatch = useDispatch()
  const { items, selectedId, status, error } = useSelector((s) => s.interaction)

  useEffect(() => {
    dispatch(fetchInteractions())
  }, [dispatch])

  return (
    <div className="panel" style={{ maxWidth: 380, borderRight: '1px solid #333' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, alignItems: 'center' }}>
        <strong>Interactions</strong>
        <button onClick={() => dispatch(newInteraction())}>New</button>
      </div>

      <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
        <button onClick={() => dispatch(fetchInteractions())} disabled={status === 'loading'}>
          Refresh
        </button>
      </div>

      {error ? <div style={{ color: 'tomato', marginTop: 8 }}>{error}</div> : null}

      <div style={{ marginTop: 12, display: 'grid', gap: 8 }}>
        {items.map((it) => (
          <button
            key={it.id}
            onClick={() => dispatch(fetchInteractionById(it.id))}
            style={{
              textAlign: 'left',
              borderColor: it.id === selectedId ? '#646cff' : 'transparent',
            }}
          >
            <div>
              <strong>{it.hcp_name || 'Unknown HCP'}</strong>
            </div>
            <div style={{ fontSize: 12, opacity: 0.8 }}>{it.date || ''}</div>
            <div style={{ fontSize: 12, opacity: 0.8 }}>{it.topics || ''}</div>
          </button>
        ))}
      </div>
    </div>
  )
}

