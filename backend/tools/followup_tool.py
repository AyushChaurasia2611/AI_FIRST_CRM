from config import get_groq_client

from schemas import InteractionState

client = get_groq_client()


def followup_tool(state: InteractionState) -> InteractionState:
    """
    Suggests structured follow-up actions.
    """
    prompt = """
You are an assistant that suggests clear follow-up actions for an HCP interaction.
Given the current interaction details, list 2–4 actionable follow-up steps as bullet points.
Return plain text only (no JSON).

Current interaction:
{state}
""".strip().format(
        state=state.model_dump()
    )

    res = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
    )
    state.followup = res.choices[0].message.content.strip()
    return state
