import { useSelector } from 'react-redux'

const fields = [
  { key: 'hcp_name', label: 'HCP Name', icon: '👤' },
  { key: 'date', label: 'Date', icon: '📅' },
  { key: 'topics', label: 'Topics Discussed', icon: '📋' },
  { key: 'sentiment', label: 'Sentiment', icon: '😊' },
  { key: 'materials', label: 'Materials Shared', icon: '📚' },
]

export default function FormPanel() {
  const interaction = useSelector((s) => s.interaction.interaction || {})

  return (
    <div className="panel form-panel">
      <h3>Log HCP Interaction</h3>
      
      {/* Summary Card */}
      <div className="interaction-summary">
        <h4>Current Interaction</h4>
        {Object.keys(interaction).length > 0 ? (
          <div>
            {fields.map((field) => (
              <div key={field.key} className="summary-item">
                <span className="summary-label">{field.icon} {field.label}</span>
                <span className={`summary-value ${!interaction[field.key] ? 'empty' : ''}`}>
                  {interaction[field.key] || 'Not provided'}
                </span>
              </div>
            ))}
            <div className="summary-item">
              <span className="summary-label">📝 Summary</span>
              <span className={`summary-value ${!interaction.summary ? 'empty' : ''}`}>
                {interaction.summary || 'Not provided'}
              </span>
            </div>
            <div className="summary-item">
              <span className="summary-label">🔄 Follow-up</span>
              <span className={`summary-value ${!interaction.followup ? 'empty' : ''}`}>
                {interaction.followup || 'Not provided'}
              </span>
            </div>
          </div>
        ) : (
          <p>No interaction data yet. Start by describing an interaction in the chat panel.</p>
        )}
      </div>
      
      <div style={{ marginTop: 12, display: 'grid', gap: 16 }}>
        {fields.map((f) => (
          <div key={f.key} className="form-field">
            <label>
              {f.icon} {f.label}
            </label>
            <input value={interaction[f.key] || ''} disabled />
          </div>
        ))}

        <div className="form-field">
          <label>📝 Summary</label>
          <textarea value={interaction.summary || ''} disabled />
        </div>

        <div className="form-field">
          <label>🔄 Follow-up Actions</label>
          <textarea value={interaction.followup || ''} disabled />
        </div>
      </div>
    </div>
  )
}