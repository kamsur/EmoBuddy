import time
import os
import json
import uuid
from datetime import datetime
import threading

from SpeechToText import getSpeechToText
from TextToSpeech import getTextToSpeech
from LargeLanguageModels import getLargeLanguageModel
from OutputCapture import Capturing
from NPCExpression import get_npc_expression_analyzer

# =========================
# OpenAI Emotion / Redaction
# =========================
try:
    from openai import OpenAI

    _OPENAI_AVAILABLE = True
except ImportError:
    OpenAI = None
    _OPENAI_AVAILABLE = False

EMOTION_LABELS = ["anxiety", "boredom", "sadness", "happiness", "neutral", "none"]

EMOTION_SYSTEM_PROMPT = """
You receive a single user utterance (one message in a conversation).

Task 1 – PII redaction:
- Replace any personally identifying information (real names, usernames, emails, phone numbers,
  exact addresses, companies, schools, IDs, etc.) with generic placeholders like:
  [PERSON_1], [CITY], [COMPANY], [SCHOOL], [EMAIL], [PHONE], [ACCOUNT_ID].
- Preserve wording and emotional content as much as possible.

Task 2 – Emotion classification:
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
  "redacted_text": "...",
  "sentiment": "anxiety|boredom|sadness|happiness|neutral|none",
  "confidence": 0.0-1.0,
  "notes": "short explanation (optional)"
}
"""

# Global OpenAI client cache (per-process)
_emotion_client = None
_emotion_client_lock = threading.Lock()


def _get_openai_client(api_key: str):
    global _emotion_client
    if not _OPENAI_AVAILABLE:
        return None
    with _emotion_client_lock:
        if _emotion_client is None:
            _emotion_client = OpenAI(api_key=api_key)
        return _emotion_client


def analyze_utterance(raw_text: str, api_key: str) -> dict:
    """
    Returns:
        {
          "redacted_text": str,
          "sentiment": one of EMOTION_LABELS,
          "confidence": float [0,1],
          "notes": str (optional)
        }
    If OpenAI is not available or api_key is empty, falls back to a neutral "none".
    """
    if not _OPENAI_AVAILABLE or not api_key:
        return {
            "redacted_text": raw_text,
            "sentiment": "none",
            "confidence": 0.0,
            "notes": "OpenAI not configured; defaulted to none.",
        }

    client = _get_openai_client(api_key)
    try:
        resp = client.chat.completions.create(
            model="gpt-4.1-mini",  # adjust if you want a different model
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": EMOTION_SYSTEM_PROMPT},
                {"role": "user", "content": raw_text},
            ],
        )
        content = resp.choices[0].message.content
        result = json.loads(content)

        if result.get("sentiment") not in EMOTION_LABELS:
            result["sentiment"] = "none"
        result["confidence"] = float(result.get("confidence", 0.0))
        if result["confidence"] < 0.0:
            result["confidence"] = 0.0
        if result["confidence"] > 1.0:
            result["confidence"] = 1.0

        # Ensure required fields exist
        result.setdefault("redacted_text", raw_text)
        result.setdefault("notes", "")

        return result
    except Exception as e:
        # On any error, fall back to neutral
        return {
            "redacted_text": raw_text,
            "sentiment": "none",
            "confidence": 0.0,
            "notes": f"Emotion analysis failed: {e}",
        }


# =========================
# Public log (JSONL) for review/veto
# =========================

PUBLIC_LOG_PATH = os.environ.get(
    "PUBLIC_EMOTION_LOG",
    "logs/public_emotion_log.jsonl",
)
_public_log_lock = threading.Lock()


def log_public_emotion_entry(entry: dict):
    """
    Append a single anonymized emotion entry to a JSONL log file.
    Entry MUST already contain keys:
        id, timestamp, redacted_text, sentiment, confidence, notes
    """
    os.makedirs(os.path.dirname(PUBLIC_LOG_PATH), exist_ok=True)
    line = json.dumps(entry, ensure_ascii=False)
    with _public_log_lock:
        with open(PUBLIC_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")


# =========================
# Main client listener
# =========================


def client_listener(connection, address, args):
    print(f"Connection from {address} has been established")
    client_log_folder = f"logs/{address[0]}_{address[1]}_{time.time()}"
    os.makedirs(client_log_folder, exist_ok=True)
    with open(f"{client_log_folder}/log.txt", "w") as f:
        f.write(f"Connection from {address} has been established at {time.time()}\n")

    client_config_lengths = int.from_bytes(connection.recv(4), byteorder="little")
    received = 0
    buf = b""
    while received < client_config_lengths:
        data = connection.recv(client_config_lengths - received)
        received += len(data)
        buf += data

    received_config = buf.decode("utf-8")
    model_names = buf.decode("utf-8").split(",")[0:3]
    api_keys = buf.decode("utf-8").split(",")[3:7]
    storeHistory = buf.decode("utf-8").split(",")[7]
    OpenAIVoice = buf.decode("utf-8").split(",")[8]
    if OpenAIVoice not in ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]:
        OpenAIVoice = "alloy"
    preprompt = buf.decode("utf-8").split(",")[9:]
    preprompt = " ".join(preprompt)
    print(
        f"Received config: {received_config}\nReceived model names: {model_names}\nReceived API keys: {api_keys}"
    )

    if api_keys[0] != "":
        args.openai_api_key = api_keys[0]
    if api_keys[1] != "":
        args.amazon_access_key_id = api_keys[1]
    if api_keys[2] != "":
        args.amazon_secret_key = api_keys[2]
    if api_keys[3] != "":
        args.google_api_key = api_keys[3]

    print("**" * 50)

    # Initialize NPC Expression Analyzer with OpenAI API key
    use_openai_expressions = getattr(args, "npc_use_openai_analysis", True) and getattr(
        args, "npc_expressions_enabled", True
    )
    npc_analyzer = get_npc_expression_analyzer(
        openai_api_key=args.openai_api_key if use_openai_expressions else None,
        use_openai=use_openai_expressions,
    )

    try:
        with Capturing() as output:
            STT = getSpeechToText(
                model_names[0],
                args.openai_api_key,
                args.amazon_access_key_id,
                args.amazon_secret_key,
            )
            if "_stream" in model_names[1]:
                args.stream = True
                model_names[1] = model_names[1].replace("_stream", "")
            LLM = getLargeLanguageModel(
                model_names[1], args.openai_api_key, args.google_api_key, args.stream
            )
            TTS = getTextToSpeech(
                model_names[2],
                args.openai_api_key,
                args.amazon_access_key_id,
                args.amazon_secret_key,
                OpenAIVoice,
            )
        connection.send("!OK".encode("utf-8"))
    except Exception as e:
        print(f"Error: {e}")
        connection.send("!ERR".encode("utf-8"))
        connection.close()
        return

    print("Models loaded successfully. Ready to receive audio data.")
    chat_history = []

    lastPartFlag = 0
    while True:
        if lastPartFlag == 2:
            break
        lastPartFlag = 0
        receivedPart = 0
        received_text = ""
        while lastPartFlag == 0 and receivedPart < 100:
            try:
                print(f"Waiting to receive audio data (part {receivedPart + 1})...")
                messsage_length = int.from_bytes(connection.recv(4), byteorder="little")
                print(f"Received message length: {messsage_length} bytes")
                lastPartFlag = int.from_bytes(connection.recv(1), byteorder="little")
                print(f"Last part flag: {lastPartFlag}")
                received = 0
                receivedPart += 1
                buf = b""
                while received < messsage_length:
                    data = connection.recv(messsage_length - received)
                    received += len(data)
                    buf += data
                print(f"Received {len(buf)} bytes of audio data (part {receivedPart})")
                if buf is None or len(buf) == 0:
                    connection.close()
                    return
                with open(f"tmp/TTS_ex_server_input_{receivedPart}.wav", "wb") as f:
                    f.write(buf)
                start = time.time()
                with Capturing() as output:
                    try:
                        received_text_part = STT.forward(buf).strip()
                    except Exception as stt_error:
                        # Handle STT errors (like OpenAI API connection errors)
                        print(f"Speech-to-text error: {stt_error}")
                        import traceback

                        traceback.print_exc()

                        # Try to send error message to client and continue
                        try:
                            error_msg = f"STT Error: Unable to transcribe audio. {str(stt_error)}"
                            connection.send(error_msg.encode("utf-8"))
                        except Exception:
                            pass

                        # Skip this audio part but don't close connection
                        print("Skipping this audio part due to STT error")
                        continue

                print(f"Transcribed text (part {receivedPart}): {received_text_part}")
                received_text += received_text_part
                speech2text_time = time.time() - start
            except ConnectionResetError:
                print("Connection closed by client")
                connection.close()
                break
            except Exception as e:
                print(f"Error receiving/processing audio: {e}")
                import traceback

                traceback.print_exc()
                connection.close()
                return

        # =========================
        # Emotion analysis + logging (on full user utterance)
        # =========================
        emotion_entry = None
        emotion_json_bytes = b""
        try:
            emotion_result = analyze_utterance(received_text, args.openai_api_key)
            # Build anonymized entry for public log
            emotion_entry = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
                "redacted_text": emotion_result["redacted_text"],
                "sentiment": emotion_result["sentiment"],
                "confidence": emotion_result["confidence"],
                "notes": emotion_result.get("notes", ""),
            }
            log_public_emotion_entry(emotion_entry)
            emotion_json_bytes = json.dumps(emotion_entry).encode("utf-8")
        except Exception as e:
            print(f"Emotion analysis/logging failed: {e}")
            # Fallback neutral block so protocol stays consistent
            emotion_entry = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat(timespec="seconds") + "Z",
                "redacted_text": received_text,
                "sentiment": "none",
                "confidence": 0.0,
                "notes": f"Emotion analysis/logging failed: {e}",
            }
            emotion_json_bytes = json.dumps(emotion_entry).encode("utf-8")

        emotion_length = len(emotion_json_bytes)

        # Default text buffer (overridden below for actual responses)
        text_bytes = b""
        text_length = 0

        # =========================
        # Large language model (NPC reply)
        # =========================
        # Generate complete LLM response (collect streaming chunks if needed)
        start = time.time()
        with Capturing() as output:
            response_text_buffer = LLM.forward(received_text, chat_history, preprompt)

        # Collect complete response text
        if args.stream:
            # Collect all chunks into complete response
            response_text = ""
            for chunk in response_text_buffer:
                content = chunk.choices[0].delta.content
                if content is not None:
                    response_text += content
        else:
            response_text = response_text_buffer

        gpt_time = time.time() - start

        # Get NPC expression for the complete response
        expression_data = npc_analyzer.get_expression(response_text)

        # Generate complete audio for entire response
        response_audio_path = "tmp/TTS_ex_server_output.wav"
        start = time.time()
        with Capturing() as output:
            TTS.forward_to_file(response_text, response_audio_path)
        response_audio = open(response_audio_path, "rb").read()
        text2speech_time = time.time() - start

        # Encode expression data as JSON
        expression_json = json.dumps(expression_data).encode("utf-8")
        expression_length = len(expression_json)

        # LLM full reply text
        text_bytes = response_text.encode("utf-8")
        text_length = len(text_bytes)

        # Send complete packet:
        # audio_length(4)
        # + expression_length(4) + expression_json
        # + emotion_length(4) + emotion_json
        # + text_length(4) + text_bytes
        # + audio
        packet = (
            len(response_audio).to_bytes(4, byteorder="little")
            + expression_length.to_bytes(4, byteorder="little")
            + expression_json
            + emotion_length.to_bytes(4, byteorder="little")
            + emotion_json_bytes
            + text_length.to_bytes(4, byteorder="little")
            + text_bytes
            + response_audio
        )
        connection.send(packet)

        if not (storeHistory == "nostore"):
            chat_history.append({"user": received_text, "assistant": response_text})

        # append the logs
        with open(f"{client_log_folder}/log.txt", "a", encoding="utf-8") as f:
            f.write("-" * 50 + "\n")
            f.write(f"Received config: {received_config}\n")
            f.write(f"Received audio length: {len(response_audio)}\n")
            f.write(f"Speech2Text time: {speech2text_time} seconds\n")
            f.write(f"Received text: {received_text}\n")
            f.write(f"GPT time: {gpt_time} seconds\n")
            f.write(f"Response text: {response_text}\n")
            f.write(f"Text2Speech time: {text2speech_time} seconds\n")
            if emotion_entry is not None:
                f.write(
                    f"Emotion entry: {emotion_entry['sentiment']} "
                    f"(conf={emotion_entry['confidence']}, id={emotion_entry['id']})\n"
                )
            f.write("-" * 50 + "\n")

        if args.verbose:
            print("-" * 50)
            print(f"Received text: {received_text}")
            print(f"Response text: {response_text}")
            print(
                f"Speech2Text time: {speech2text_time} seconds, "
                f"GPT time: {gpt_time} seconds, "
                f"Text2Speech time: {text2speech_time} seconds"
            )
            if emotion_entry is not None:
                print(
                    f"Emotion: {emotion_entry['sentiment']} "
                    f"(conf={emotion_entry['confidence']}, id={emotion_entry['id']})"
                )
            print("-" * 50)

        # send audio data to client
        time.sleep(0.01)
