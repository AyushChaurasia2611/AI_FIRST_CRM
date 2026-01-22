import json
import re
from datetime import datetime, timedelta

from config import get_groq_client
from schemas import InteractionState

# Import the shared JSON parsing function
from utils import _json_from_llm

client = get_groq_client()


def _normalize_date(raw_date: str) -> str:
    """
    Normalize date strings, converting relative dates like 'today', 'yesterday' to ISO format.
    """
    if not raw_date:
        return raw_date
    
    raw_lower = raw_date.lower().strip()
    today = datetime.now()
    
    if 'today' in raw_lower or 'now' in raw_lower:
        return today.strftime('%Y-%m-%d')
    elif 'yesterday' in raw_lower:
        yesterday = today - timedelta(days=1)
        return yesterday.strftime('%Y-%m-%d')
    elif 'tomorrow' in raw_lower:
        tomorrow = today + timedelta(days=1)
        return tomorrow.strftime('%Y-%m-%d')
    else:
        # If it's already in YYYY-MM-DD format, return as is
        import re
        if re.match(r'^\d{4}-\d{2}-\d{2}$', raw_date):
            return raw_date
        # Try to parse other formats
        try:
            # Handle MM/DD/YYYY or DD/MM/YYYY formats
            if '/' in raw_date:
                parts = raw_date.split('/')
                if len(parts) == 3:
                    # Check if first part looks like year (4 digits) -> YYYY/MM/DD
                    if len(parts[0]) == 4:
                        return raw_date  # Already in YYYY/MM/DD
                    # Otherwise assume MM/DD/YYYY -> convert to YYYY-MM-DD
                    month, day, year = parts
                    return f'{year}-{month.zfill(2)}-{day.zfill(2)}'
            return raw_date  # Return as is if we can't process it
        except:
            return raw_date

def log_interaction_tool(state: InteractionState) -> InteractionState:
  """
  Takes free text from state.last_user_message and fills the interaction fields.
  """
  from datetime import datetime
  message = state.last_user_message or ""
  current_date = datetime.now().strftime('%Y-%m-%d')
  prompt = f"""
You are an AI assistant that extracts structured interaction data for an HCP CRM.
Today's date is {current_date}. Given the user message, extract:
- hcp_name
- date (ISO format YYYY-MM-DD; if the message mentions relative dates like "yesterday", "today", or "tomorrow", convert to the actual corresponding date in ISO format based on today's date which is {current_date})
- topics (comma-separated key topics discussed)
- sentiment (Positive, Neutral, or Negative)
- materials (short phrase describing materials shared, e.g. "brochures", "slides")

IMPORTANT: When encountering relative dates:
- If message says "yesterday", return the actual date of yesterday (one day before {current_date}) in YYYY-MM-DD format
- If message says "today", return the actual date of today ({current_date}) in YYYY-MM-DD format  
- If message says "tomorrow", return the actual date of tomorrow (one day after {current_date}) in YYYY-MM-DD format

Return ONLY valid JSON in this exact shape:
{{
  "hcp_name": "...",
  "date": "...",
  "topics": "...",
  "sentiment": "...",
  "materials": "..."
}}
User message:
{message}
""".strip()

  res = client.chat.completions.create(
      model="llama-3.1-8b-instant",
      messages=[{"role": "user", "content": prompt}],
      temperature=0.2,
  )
  content = res.choices[0].message.content.strip()
  
  try:
      data = _json_from_llm(content)
  except ValueError as e:
      print(f"JSON parsing error: {e}")
      return state

  # Process each field, with special handling for date
  for field in ["hcp_name", "topics", "sentiment", "materials"]:
      setattr(state, field, data.get(field) or getattr(state, field))
  
  # Handle date with normalization
  raw_date = data.get("date")
  if raw_date:
      normalized_date = _normalize_date(raw_date)
      setattr(state, "date", normalized_date)
  else:
      setattr(state, "date", getattr(state, "date"))

  return state
