from openai import OpenAI, APIConnectionError
from .Base import Speech2Text
import io


class OpenAI_whisper(Speech2Text):
    def __init__(self, api_key, model="whisper-1"):
        """
        Initializes the OpenAI API.

        Args:
            api_key (str): The API key for the OpenAI account.
            model (str, optional): The model name. Defaults to "whisper-1".
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def forward_(self, audio):
        """
        # Sends the audio to the model and returns the transcript.

        Args:
            audio (bytes): The audio file to transcribe.

        Returns:
            str: The transcript of the audio.
        """
        try:
            audio = io.BytesIO(audio)
            audio.name = "audio.wav"
            transcript = self.client.audio.transcriptions.create(
                model=self.model, file=audio, response_format="text", language="En"
            )
            return transcript
        except APIConnectionError as e:
            error_msg = (
                f"OpenAI API connection failed: {e}\n"
                "Possible causes:\n"
                "  - No internet connection\n"
                "  - DNS resolution failure\n"
                "  - Firewall/proxy blocking OpenAI API\n"
                "  - OpenAI service unavailable\n"
                "Please check your network connection and try again."
            )
            raise APIConnectionError(error_msg, request=e.request) from e
