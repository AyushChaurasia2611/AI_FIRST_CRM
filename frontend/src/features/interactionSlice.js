import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'

export const sendChat = createAsyncThunk('interaction/chat', async (message) => {
  const r = await fetch('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })
  if (!r.ok) {
    const text = await r.text().catch(() => '')
    throw new Error(`${r.status} ${r.statusText}${text ? ' - ' + text : ''}`)
  }
  return await r.json()
})

const slice = createSlice({
  name: 'interaction',
  initialState: {
    interaction: {},
    messages: [],
    status: 'idle',
    error: null,
  },
  reducers: {
    // Clear the current interaction and messages
    clearInteraction: (state) => {
      state.interaction = {};
      state.messages = [];
    },
    // Add a message manually
    addMessage: (state, action) => {
      state.messages.push(action.payload);
    }
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChat.pending, (state, action) => {
        state.status = 'loading'
        state.error = null
        state.messages.push({ role: 'user', content: action.meta.arg })
      })
      .addCase(sendChat.fulfilled, (state, action) => {
        state.status = 'idle'
        state.interaction = action.payload
        
        // Create a formatted response for the assistant message
        const { id, hcp_name, date, topics, sentiment, materials, summary, followup } = action.payload;
        
        let responseText = "Interaction logged successfully! Here's the extracted information:\n\n";
        if (hcp_name) responseText += `👤 HCP Name: ${hcp_name}\n`;
        if (date) responseText += `📅 Date: ${date}\n`;
        if (topics) responseText += `📋 Topics: ${topics}\n`;
        if (sentiment) responseText += `😊 Sentiment: ${sentiment}\n`;
        if (materials) responseText += `📚 Materials: ${materials}\n`;
        if (summary) responseText += `📝 Summary: ${summary}\n`;
        if (followup) responseText += `🔄 Follow-up: ${followup}\n`;
        
        if (responseText === "Interaction logged successfully! Here's the extracted information:\n\n") {
          responseText = "Interaction processed. No specific details were extracted from your message."
        }
        
        state.messages.push({ role: 'assistant', content: responseText })
      })
      .addCase(sendChat.rejected, (state, action) => {
        state.status = 'idle'
        state.error = action.error?.message || 'Chat failed'
      })
  },
})

export const { clearInteraction, addMessage } = slice.actions;

export default slice.reducer