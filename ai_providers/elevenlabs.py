"""
Real audio (text-to-speech) generation via ElevenLabs.

Docs: POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}
"""
import requests

from . import GenerationError


class ElevenLabsProvider:
    name = "elevenlabs"

    def __init__(self, config):
        self.api_key = config.get("ELEVENLABS_API_KEY")
        self.voice_id = config.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
        if not self.api_key:
            raise GenerationError("ElevenLabs API key is not configured")

    def generate_audio(self, prompt: str):
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        payload = {
            "text": prompt,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
        }
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
        except requests.RequestException as exc:
            raise GenerationError(f"Could not reach ElevenLabs: {exc}") from exc

        if response.status_code != 200:
            raise GenerationError(
                f"ElevenLabs audio generation failed ({response.status_code}): {response.text[:300]}"
            )
        return response.content, "mp3"

    # ElevenLabs does not generate images or video
    def generate_image(self, prompt: str):
        raise GenerationError("ElevenLabs provider does not support image generation")

    def generate_video(self, prompt: str):
        raise GenerationError("ElevenLabs provider does not support video generation")
