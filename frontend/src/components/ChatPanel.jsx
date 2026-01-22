import { useDispatch, useSelector } from 'react-redux'
import { sendChat } from '../features/interactionSlice'
import { useState } from 'react'


export default function ChatPanel() {
  const [msg, setMsg] = useState('')
  const dispatch = useDispatch()
  
  const send = async () => {
    if (!msg.trim()) return;
    await dispatch(sendChat(msg))
    setMsg('')
  }
  
  const { messages, status, error } = useSelector(s => s.interaction)
  
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };
  
  return (
    <div className="panel chat-panel">
      <h3>AI Assistant</h3>
      
      <div className="messages-container">
        {messages.length > 0 ? (
          messages.map((m, idx) => (
            <div key={idx} className={`message ${m.role}`}>
              <strong>{m.role === 'user' ? '👤 You' : '🤖 AI Assistant'}:</strong>
              <div className="message-text">
                {typeof m.content === 'string' ? m.content : JSON.stringify(m.content, null, 2)}
              </div>
            </div>
          ))
        ) : (
          <div className="no-messages">
            Describe interaction details here (e.g., "Met Dr. Smith, discussed Product X, positive sentiment, shared brochure") or ask for help.
          </div>
        )}
      </div>
      
      <div className="input-area">
        <textarea 
          value={msg} 
          onChange={e => setMsg(e.target.value)} 
          onKeyPress={handleKeyPress}
          placeholder="Describe interaction or ask for help..."
        />
        <button 
          className="send-button" 
          onClick={send} 
          disabled={!msg.trim() || status === 'loading'}
        >
          {status === 'loading' ? (
            <>
              <span className="spinner"></span> Processing...
            </>
          ) : (
            'Send Message'
          )}
        </button>
        
        {status === 'loading' && (
          <div className="status-loading">AI is processing your request...</div>
        )}
        
        {error && (
          <div className="status-error">{error}</div>
        )}
      </div>
    </div>
  )
}