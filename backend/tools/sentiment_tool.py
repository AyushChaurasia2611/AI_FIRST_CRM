import json
import re

from config import get_groq_client
from schemas import InteractionState

# Import the shared JSON parsing function
from utils import _json_from_llm

client = get_groq_client()


def sentiment_tool(state: InteractionState) -> InteractionState:
  """
  Re-evaluates sentiment only, using the latest user message.
  """
  message = state.last_user_message or ""
  prompt = f"""
You are a sentiment classifier for HCP interactions.
Return ONLY JSON like:
{{"sentiment": "Positive"}}  // or Neutral, Negative

Text:
{message}
""".strip()

  res = client.chat.completions.create(
      model="llama-3.1-8b-instant",
      messages=[{"role": "user", "content": prompt}],
      temperature=0.0,
  )
  content = res.choices[0].message.content.strip()
  
  try:
      data = _json_from_llm(content)
  except ValueError as e:
      print(f"JSON parsing error: {e}")
      return state
  if "sentiment" in data:
      state.sentiment = data["sentiment"]
  return state
