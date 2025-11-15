import json
from openai import OpenAI

EMOTION_LABELS = ["anxiety", "boredom", "sadness", "happiness", "neutral", "none"]

# --- System prompts ---

PII_SYSTEM_PROMPT = """
You receive a single user utterance (one message in a conversation).

Task – PII redaction ONLY:
- Replace any personally identifying information (real names, usernames, emails, phone numbers,
  exact addresses, companies, schools, IDs, etc.) with generic placeholders like:
  [PERSON_1], [CITY], [COMPANY], [SCHOOL], [EMAIL], [PHONE], [ACCOUNT_ID].
- Preserve wording and emotional content as much as possible.
- Do NOT summarize or translate.
- Do NOT classify emotion.

Output STRICTLY this JSON object:

{
  "redacted_text": "..."
}
"""

EMOTION_SYSTEM_PROMPT = """
You receive a single user utterance that has ALREADY been anonymized.
Do NOT attempt to de-anonymize or infer identities.

Task – Emotion classification ONLY:
- Classify the user's emotional state into exactly one of:
  anxiety, boredom, sadness, happiness, neutral, none.

Definitions:
- anxiety: worry, fear, tension, stress, panic.
- boredom: disinterest, restlessness, "nothing to do", doom-scrolling type state.
- sadness: low mood, disappointment, grief, loneliness, hopelessness.
- happiness: positive mood, joy, relief, excitement, satisfaction.
- neutral: mildly emotional or mixed content, but nothing clearly dominant.
- none: purely factual/technical, no noticeable emotion.

Output STRICTLY this JSON object:

{
  "sentiment": "anxiety|boredom|sadness|happiness|neutral|none",
  "confidence": 0.0-1.0,
  "notes": "short explanation (optional)"
}
"""


def get_openai_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key)


def _call_redaction(raw_text: str, client: OpenAI) -> dict:
    """
    LLM call #1: PII redaction.
    Returns: { "redacted_text": str }
    """
    resp = client.responses.create(
        model="gpt-4.1-mini",
        instructions=PII_SYSTEM_PROMPT,
        input=raw_text,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "RedactionResult",
                "schema": {
                    "type": "object",
                    "properties": {
                        "redacted_text": {"type": "string"},
                    },
                    "required": ["redacted_text"],
                    "additionalProperties": False,
                },
            },
        },
    )

    json_str = resp.output[0].content[0].text
    result = json.loads(json_str)

    # Fallback to raw_text if something goes wrong
    redacted_text = result.get("redacted_text", "").strip() or raw_text
    return {"redacted_text": redacted_text}


def _call_emotion(redacted_text: str, client: OpenAI) -> dict:
    """
    LLM call #2: Emotion classification on already-redacted text.
    Returns:
    {
        "sentiment": one of EMOTION_LABELS,
        "confidence": float [0,1],
        "notes": str
    }
    """
    resp = client.responses.create(
        model="gpt-4.1-mini",
        instructions=EMOTION_SYSTEM_PROMPT,
        input=redacted_text,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "EmotionClassification",
                "schema": {
                    "type": "object",
                    "properties": {
                        "sentiment": {
                            "type": "string",
                            "enum": EMOTION_LABELS,
                        },
                        "confidence": {
                            "type": "number",
                            "minimum": 0.0,
                            "maximum": 1.0,
                        },
                        "notes": {"type": "string"},
                    },
                    "required": ["sentiment", "confidence"],
                    "additionalProperties": False,
                },
            },
        },
    )

    json_str = resp.output[0].content[0].text
    result = json.loads(json_str)

    sentiment = result.get("sentiment", "none")
    if sentiment not in EMOTION_LABELS:
        sentiment = "none"

    confidence = float(result.get("confidence", 0.0))
    if confidence < 0.0:
        confidence = 0.0
    if confidence > 1.0:
        confidence = 1.0

    notes = result.get("notes", "")

    return {
        "sentiment": sentiment,
        "confidence": confidence,
        "notes": notes,
    }


def analyze_utterance(raw_text: str, client: OpenAI) -> dict:
    """
    Takes raw user text and returns a dict:
    {
        "redacted_text": str,
        "sentiment": one of EMOTION_LABELS,
        "confidence": float [0,1],
        "notes": str
    }

    Implemented as TWO separate LLM calls:
      1) PII redaction on raw_text
      2) Emotion classification on redacted_text
    """
    # 1) Redaction
    redaction = _call_redaction(raw_text, client)
    redacted_text = redaction["redacted_text"]

    # 2) Emotion classification
    emotion = _call_emotion(redacted_text, client)

    return {
        "redacted_text": redacted_text,
        "sentiment": emotion["sentiment"],
        "confidence": emotion["confidence"],
        "notes": emotion.get("notes", ""),
    }
