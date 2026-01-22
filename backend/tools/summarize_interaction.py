from config import get_groq_client

from schemas import InteractionState

client = get_groq_client()


def summarize_tool(state: InteractionState) -> InteractionState:
    """
    Produces a natural-language summary of the interaction.
    """
    summary_source = {
        "hcp_name": state.hcp_name,
        "date": state.date,
        "topics": state.topics,
        "sentiment": state.sentiment,
        "materials": state.materials,
        "followup": state.followup,
    }

    prompt = f"Create a concise paragraph summarizing this interaction:\n{summary_source}"

    res = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
    )
    state.summary = res.choices[0].message.content.strip()
    return state
