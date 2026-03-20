import json

import anthropic

import config

CLAUDE_MODEL = "claude-sonnet-4-20250514"

SYSTEM_PROMPT = (
    "You are a skilled content writer. Rewrite the following article in your own words. "
    "Keep the same meaning and key information. Make it engaging and natural. "
    "Write in the same language as the original article. "
    'Output ONLY a JSON object with two keys: "title" and "body". '
    "No markdown fences, no extra text."
)


class RewriterError(Exception):
    pass


def rewrite_content(title: str, body: str) -> dict:
    """Rewrite article content using Claude API.

    Returns:
        dict with keys: title, body
    """
    if not config.ANTHROPIC_API_KEY:
        raise RewriterError("ANTHROPIC_API_KEY is not configured")

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    user_prompt = f"Original title: {title}\n\nOriginal article:\n{body}"

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
    except anthropic.APIError as e:
        raise RewriterError(f"Claude API error: {e}") from e

    raw_text = response.content[0].text

    try:
        result = json.loads(raw_text)
        return {
            "title": result.get("title", title),
            "body": result.get("body", raw_text),
        }
    except json.JSONDecodeError:
        # Fallback: use the raw response as body
        return {
            "title": title,
            "body": raw_text,
        }
