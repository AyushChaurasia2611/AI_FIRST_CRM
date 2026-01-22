import json
import re


def _json_from_llm(content: str) -> dict:
    """
    Best-effort JSON extraction from LLM output.
    The prompt always asks for pure JSON, but we defensively strip text.
    """
    content = content.strip()
    
    # Remove markdown code blocks (```json ... ``` or ``` ... ```)
    content = re.sub(r'```json\s*', '', content, flags=re.MULTILINE)
    content = re.sub(r'```\s*', '', content, flags=re.MULTILINE)
    
    # Remove comments from JSON (both // style and /* */ style)
    # Remove single-line comments
    content = re.sub(r'//.*$', '', content, flags=re.MULTILINE)
    # Remove multi-line comments
    content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
    
    # Try plain JSON first
    try:
        return json.loads(content)
    except Exception:
        pass

    # Try to find first {...} block with more sophisticated extraction
    # Look for balanced braces
    start = content.find("{")
    if start != -1:
        brace_count = 0
        for i, char in enumerate(content[start:], start):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    try:
                        json_part = content[start:i+1]
                        return json.loads(json_part)
                    except Exception:
                        continue
    
    # Try to find first [...] block (for arrays)
    start = content.find("[")
    if start != -1:
        brace_count = 0
        for i, char in enumerate(content[start:], start):
            if char == '[':
                brace_count += 1
            elif char == ']':
                brace_count -= 1
                if brace_count == 0:
                    try:
                        json_part = content[start:i+1]
                        return json.loads(json_part)
                    except Exception:
                        continue

    raise ValueError(f"Could not parse JSON from LLM output: {content!r}")