import time
import os
import json
from SpeechToText import getSpeechToText
from TextToSpeech import getTextToSpeech
from LargeLanguageModels import getLargeLanguageModel
from OutputCapture import Capturing
from NPCExpression import get_npc_expression_analyzer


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
                    received_text_part = STT.forward(buf).strip()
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

        # Large language model
        start = time.time()
        response_audio_path = "tmp/TTS_ex_server_output.wav"
        with Capturing() as output:
            response_text_buffer = LLM.forward(received_text, chat_history, preprompt)
        response_text = "" if args.stream else response_text_buffer
        gpt_time = time.time() - start
        if args.stream:
            buffer = []
            for chunk in response_text_buffer:
                content = chunk.choices[0].delta.content
                if content is not None and len(content) > 0:
                    buffer.append(content)
                    if buffer[-1] in [".", "!", "?"]:
                        response_text_part = "".join(buffer)

                        # Get NPC expression for this text part
                        expression_data = npc_analyzer.get_expression_for_sentence(
                            response_text_part
                        )

                        start = time.time()
                        with Capturing() as output:
                            TTS.forward_to_file(response_text_part, response_audio_path)
                        response_text += response_text_part
                        response_audio = open(response_audio_path, "rb").read()
                        text2speech_time = time.time() - start
                        lastPartFlag = 0

                        # Encode expression data as JSON
                        expression_json = json.dumps(expression_data).encode("utf-8")
                        expression_length = len(expression_json)

                        # Send: audio_length(4) + lastPartFlag(1) + expression_length(4) + expression_json + audio
                        response_audio = (
                            len(response_audio).to_bytes(4, byteorder="little")
                            + lastPartFlag.to_bytes(1, byteorder="little")
                            + expression_length.to_bytes(4, byteorder="little")
                            + expression_json
                            + response_audio
                        )
                        connection.send(response_audio)
                        buffer = []
            if len(buffer) > 0:
                response_text_part = "".join(buffer)

                # Get NPC expression for the final text part
                expression_data = npc_analyzer.get_expression_for_sentence(
                    response_text_part
                )

                start = time.time()
                with Capturing() as output:
                    TTS.forward_to_file(response_text_part, response_audio_path)
                response_text += response_text_part
                response_audio = open(response_audio_path, "rb").read()
                text2speech_time = time.time() - start
                lastPartFlag = 1

                # Encode expression data as JSON
                expression_json = json.dumps(expression_data).encode("utf-8")
                expression_length = len(expression_json)

                response_audio = (
                    len(response_audio).to_bytes(4, byteorder="little")
                    + lastPartFlag.to_bytes(1, byteorder="little")
                    + expression_length.to_bytes(4, byteorder="little")
                    + expression_json
                    + response_audio
                )
                connection.send(response_audio)
            else:
                lastPartFlag = 1
                response_audio = []

                # Send empty expression data
                expression_data = {
                    "expression": "neutral",
                    "emotion": "neutral",
                    "confidence": 0.0,
                    "intensity": "low",
                    "all_emotions": {},
                }
                expression_json = json.dumps(expression_data).encode("utf-8")
                expression_length = len(expression_json)

                response_audio = (
                    len(response_audio).to_bytes(4, byteorder="little")
                    + lastPartFlag.to_bytes(1, byteorder="little")
                    + expression_length.to_bytes(4, byteorder="little")
                    + expression_json
                )
                connection.send(response_audio)
        else:
            # Text to speech (non-streaming)

            # Get NPC expression for the complete response
            expression_data = npc_analyzer.get_expression(response_text)

            start = time.time()
            with Capturing() as output:
                TTS.forward_to_file(response_text, response_audio_path)
            response_audio = open(response_audio_path, "rb").read()
            # response_audio = TTS.forward(response_text)
            text2speech_time = time.time() - start

            # Encode expression data as JSON
            expression_json = json.dumps(expression_data).encode("utf-8")
            expression_length = len(expression_json)

            # Send: audio_length(4) + expression_length(4) + expression_json + audio
            response_audio = (
                len(response_audio).to_bytes(4, byteorder="little")
                + expression_length.to_bytes(4, byteorder="little")
                + expression_json
                + response_audio
            )
            connection.send(response_audio)

        if not (storeHistory == "nostore"):
            chat_history.append({"user": received_text, "assistant": response_text})

        # append the logs
        with open(f"{client_log_folder}/log.txt", "a") as f:
            f.write("-" * 50 + "\n")
            f.write(f"Received config: {received_config}\n")
            f.write(f"Received audio length: {len(response_audio)}\n")
            f.write(f"Speech2Text time: {speech2text_time} seconds\n")
            f.write(f"Received text: {received_text}\n")
            f.write(f"GPT time: {gpt_time} seconds\n")
            f.write(f"Response text: {response_text}\n")
            f.write(f"Text2Speech time: {text2speech_time} seconds\n")
            f.write("-" * 50 + "\n")

        if args.verbose:
            print("-" * 50)
            print(f"Received text: {received_text}")
            if args.stream:
                print(f"Received text parts: {response_text_part}")
            else:
                print(f"Response text: {response_text}")
            print(
                f"Speech2Text time: {speech2text_time} seconds, GPT time: {gpt_time} seconds, Text2Speech time: {text2speech_time} seconds"
            )
            print("-" * 50)

        # send audio data to client
        time.sleep(0.01)
