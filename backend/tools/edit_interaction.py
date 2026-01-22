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

def edit_interaction_tool(state: InteractionState) -> InteractionState:
  """
  Detects which fields changed and updates only those.
  """
  message = state.last_user_message or ""
  current = {
      "hcp_name": state.hcp_name,
      "date": state.date,
      "topics": state.topics,
      "sentiment": state.sentiment,
      "materials": state.materials,
      "summary": state.summary,
      "followup": state.followup,
  }

  prompt = f"""
You are updating an existing HCP interaction.
Current values (JSON):
{current}

User message describes corrections or updates.
Return ONLY JSON with ONLY the fields that should change, e.g.:
{{"hcp_name": "Dr. John", "sentiment": "Negative"}}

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
      changes = _json_from_llm(content)
  except ValueError as e:
      print(f"JSON parsing error: {e}")
      changes = {}

  for k, v in changes.items():
      if hasattr(state, k):
          if k == "date":
              # Normalize date values
              setattr(state, k, _normalize_date(str(v)))
          else:
              setattr(state, k, v)

  return state
