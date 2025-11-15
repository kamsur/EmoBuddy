import os
import json
from typing import List, Literal, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

LOG_PATH = os.environ.get("PUBLIC_EMOTION_LOG", "logs/public_emotion_log.jsonl")
VOTE_LOG_PATH = os.environ.get(
    "PUBLIC_EMOTION_VOTES_LOG", "logs/public_emotion_votes.jsonl"
)

app = FastAPI(title="Emotion Review API")


class EmotionEntry(BaseModel):
    id: str
    timestamp: str
    redacted_text: str
    sentiment: str
    confidence: float
    notes: Optional[str] = None
    # NEW: visibility flag
    is_public: bool = False


class Vote(BaseModel):
    entry_id: str
    verdict: Literal["agree", "disagree", "wrong-label"]
    suggested_label: Optional[str] = None
    comment: Optional[str] = None


class VisibilityUpdate(BaseModel):
    entry_id: str
    is_public: bool


def _read_all_entries() -> List[EmotionEntry]:
    """
    Read ALL entries from the JSONL log, no limit, no filtering.
    """
    if not os.path.exists(LOG_PATH):
        return []
    entries: List[EmotionEntry] = []
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                # Backwards compatibility: old records may not have is_public
                if "is_public" not in data:
                    data["is_public"] = False
                entries.append(EmotionEntry(**data))
            except Exception:
                continue
    return entries


def _write_entries(entries: List[EmotionEntry]) -> None:
    """
    Overwrite the log file with the given entries.
    """
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(e.model_dump_json() + "\n")


def _read_entries(limit: int = 100, public_only: bool = True) -> List[EmotionEntry]:
    """
    Read entries, optionally filter to public-only, sort by timestamp desc, apply limit.
    """
    entries = _read_all_entries()
    if public_only:
        entries = [e for e in entries if e.is_public]
    # sort newest first
    entries.sort(key=lambda e: e.timestamp, reverse=True)
    return entries[:limit]


@app.get("/entries", response_model=List[EmotionEntry])
def list_entries(limit: int = 100, public_only: bool = True):
    """
    List emotion entries.
    - public_only=True (default): only entries explicitly marked public.
    - public_only=False: all entries (public + private).
    """
    if limit <= 0:
        raise HTTPException(status_code=400, detail="limit must be > 0")
    return _read_entries(limit=limit, public_only=public_only)


@app.post("/vote")
def submit_vote(vote: Vote):
    """
    Append a vote record to the votes log.
    """
    os.makedirs(os.path.dirname(VOTE_LOG_PATH), exist_ok=True)
    record = {
        "id": f"vote-{datetime.utcnow().isoformat(timespec='seconds')}Z",
        "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "entry_id": vote.entry_id,
        "verdict": vote.verdict,
        "suggested_label": vote.suggested_label,
        "comment": vote.comment,
    }
    with open(VOTE_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "ok"}


@app.post("/visibility")
def update_visibility(update: VisibilityUpdate):
    """
    Set an entry's visibility (public / private).
    """
    entries = _read_all_entries()
    updated = False
    for i, entry in enumerate(entries):
        if entry.id == update.entry_id:
            entry.is_public = update.is_public
            entries[i] = entry
            updated = True
            break

    if not updated:
        raise HTTPException(status_code=404, detail="Entry not found")

    _write_entries(entries)
    return {"status": "ok", "entry_id": update.entry_id, "is_public": update.is_public}
