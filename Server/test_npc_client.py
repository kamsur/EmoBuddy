"""
Example Client for Testing NPC Expression System

This script demonstrates how to connect to the server and receive
audio responses with NPC expression metadata.
"""

import socket
import json


class NPCExpressionClient:
    """Client for testing NPC expression reception from server."""

    def __init__(self, host="localhost", port=9999):
        self.host = host
        self.port = port
        self.socket = None
        self.connected = False

    def connect(self):
        """Connect to the server."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            print(f"Connected to server at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False

    def send_config(
        self,
        stt_model="OpenAI_whisper",
        llm_model="OpenAI_gpt3_5_turbo",
        tts_model="OpenAI_tts",
        openai_key="",
        amazon_access_key="",
        amazon_secret_key="",
        google_key="",
        store_history="store",
        openai_voice="alloy",
        preprompt="You are a helpful assistant",
    ):
        """Send configuration to server."""
        # Build config string
        config_parts = [
            stt_model,
            llm_model,
            tts_model,
            openai_key,
            amazon_access_key,
            amazon_secret_key,
            google_key,
            store_history,
            openai_voice,
            preprompt,
        ]
        config_string = ",".join(config_parts)
        config_bytes = config_string.encode("utf-8")

        # Send config length and config
        config_length = len(config_bytes)
        self.socket.send(config_length.to_bytes(4, byteorder="little"))
        self.socket.send(config_bytes)

        # Wait for OK response
        response = self.socket.recv(3).decode("utf-8")
        if response == "!OK":
            print("Configuration accepted by server")
            return True
        else:
            print("Configuration rejected by server")
            return False

    def send_audio(self, audio_data, is_last_part=True):
        """Send audio data to server."""
        audio_length = len(audio_data)
        last_part_flag = 1 if is_last_part else 0

        # Send: length(4) + lastPartFlag(1) + audio
        message = (
            audio_length.to_bytes(4, byteorder="little")
            + last_part_flag.to_bytes(1, byteorder="little")
            + audio_data
        )
        self.socket.send(message)
        print(f"Sent {audio_length} bytes of audio data")

    def receive_response_streaming(self):
        """Receive response from server in streaming mode."""
        responses = []

        while True:
            # Read audio length
            audio_length_bytes = self.socket.recv(4)
            if len(audio_length_bytes) < 4:
                break
            audio_length = int.from_bytes(audio_length_bytes, byteorder="little")

            # Read last part flag
            last_part_flag = int.from_bytes(self.socket.recv(1), byteorder="little")

            # Read expression length
            expression_length = int.from_bytes(self.socket.recv(4), byteorder="little")

            # Read expression JSON
            expression_json = self.socket.recv(expression_length).decode("utf-8")
            expression_data = json.loads(expression_json)

            # Read audio data
            audio_data = b""
            received = 0
            while received < audio_length:
                chunk = self.socket.recv(min(audio_length - received, 4096))
                audio_data += chunk
                received += len(chunk)

            response = {
                "audio": audio_data,
                "expression": expression_data,
                "is_last": last_part_flag == 1,
            }
            responses.append(response)

            print(f"\n--- Received Response Part {len(responses)} ---")
            print(f"Audio length: {len(audio_data)} bytes")
            print(f"Expression: {expression_data['expression']}")
            print(f"Emotion: {expression_data['emotion']}")
            print(f"Confidence: {expression_data['confidence']:.2f}")
            print(f"Intensity: {expression_data['intensity']}")
            print(f"Is last part: {response['is_last']}")

            if last_part_flag == 1:
                break

        return responses

    def receive_response_non_streaming(self):
        """Receive response from server in non-streaming mode."""
        # Read audio length
        audio_length = int.from_bytes(self.socket.recv(4), byteorder="little")

        # Read expression length
        expression_length = int.from_bytes(self.socket.recv(4), byteorder="little")

        # Read expression JSON
        expression_json = self.socket.recv(expression_length).decode("utf-8")
        expression_data = json.loads(expression_json)

        # Read audio data
        audio_data = b""
        received = 0
        while received < audio_length:
            chunk = self.socket.recv(min(audio_length - received, 4096))
            audio_data += chunk
            received += len(chunk)

        print("\n--- Received Response ---")
        print(f"Audio length: {len(audio_data)} bytes")
        print(f"Expression: {expression_data['expression']}")
        print(f"Emotion: {expression_data['emotion']}")
        print(f"Confidence: {expression_data['confidence']:.2f}")
        print(f"Intensity: {expression_data['intensity']}")

        return {"audio": audio_data, "expression": expression_data}

    def save_audio(self, audio_data, filename="output.wav"):
        """Save audio data to WAV file."""
        with open(filename, "wb") as f:
            f.write(audio_data)
        print(f"Saved audio to {filename}")

    def disconnect(self):
        """Disconnect from server."""
        if self.socket:
            self.socket.close()
            self.connected = False
            print("Disconnected from server")

    def display_expression_info(self, expression_data):
        """Display detailed expression information."""
        print("\n" + "=" * 60)
        print("NPC EXPRESSION DETAILS")
        print("=" * 60)
        print(f"Expression:     {expression_data['expression']}")
        print(f"Emotion:        {expression_data['emotion']}")
        print(f"Confidence:     {expression_data['confidence']:.2%}")
        print(f"Intensity:      {expression_data['intensity']}")
        print("\nAll Emotion Scores:")
        for emotion, score in expression_data["all_emotions"].items():
            bar = "█" * int(score * 20)
            print(f"  {emotion:12} [{score:.2f}] {bar}")
        print("=" * 60 + "\n")


def test_with_sample_audio():
    """Test the client with a sample audio file."""
    client = NPCExpressionClient(host="localhost", port=9999)

    # Connect to server
    if not client.connect():
        return

    # Send configuration
    if not client.send_config():
        client.disconnect()
        return

    # Load sample audio file (if exists)
    try:
        with open("sample_audio.wav", "rb") as f:
            audio_data = f.read()

        # Send audio
        client.send_audio(audio_data, is_last_part=True)

        # Receive response (non-streaming mode)
        response = client.receive_response_non_streaming()

        # Display expression info
        client.display_expression_info(response["expression"])

        # Save received audio
        client.save_audio(response["audio"], "received_response.wav")

    except FileNotFoundError:
        print(
            "No sample_audio.wav file found. Please provide an audio file for testing."
        )
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback

        traceback.print_exc()
    finally:
        client.disconnect()


def simulate_expressions():
    """Simulate different expressions for demonstration."""
    from NPCExpression import get_npc_expression_analyzer

    analyzer = get_npc_expression_analyzer()

    test_sentences = [
        "I'm so happy to help you with that!",
        "I'm sorry, but that's not possible.",
        "Wow! That's absolutely incredible!",
        "Let me think about this for a moment...",
        "I'm definitely sure that's the right answer.",
        "I'm worried this might not work.",
        "Here is the information you requested.",
    ]

    print("\n" + "=" * 60)
    print("NPC EXPRESSION SIMULATION")
    print("=" * 60 + "\n")

    for i, sentence in enumerate(test_sentences, 1):
        print(f'\nTest {i}: "{sentence}"')
        expression_data = analyzer.get_expression(sentence)

        print(f"  → Expression: {expression_data['expression']}")
        print(f"  → Emotion: {expression_data['emotion']}")
        print(f"  → Confidence: {expression_data['confidence']:.2%}")
        print(f"  → Intensity: {expression_data['intensity']}")


if __name__ == "__main__":
    print(
        """
    NPC Expression Test Client
    ==========================
    
    Options:
    1. Test with server connection (requires running server)
    2. Simulate expressions locally (no server needed)
    """
    )

    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "1":
        print("\nMake sure the server is running before proceeding!")
        input("Press Enter to continue...")
        test_with_sample_audio()
    elif choice == "2":
        simulate_expressions()
    else:
        print("Invalid choice. Running simulation...")
        simulate_expressions()
