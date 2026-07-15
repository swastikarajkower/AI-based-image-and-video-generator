"""
Free image generation via Pollinations.AI - no API key required.

Docs / how it works: a GET request to
https://image.pollinations.ai/prompt/{url-encoded prompt}
returns the generated image directly in the response body.
"""
import random
import urllib.parse

import requests

from . import GenerationError


class PollinationsProvider:
    name = "pollinations"

    def __init__(self, config):
        self.base_url = "https://image.pollinations.ai/prompt"
        # Optional: a Pollinations API token increases rate limits / removes
        # the queue. Totally optional - the service works without one.
        self.api_token = config.get("POLLINATIONS_API_TOKEN", "")
        self.model = config.get("POLLINATIONS_MODEL", "flux")

    def generate_image(self, prompt: str):
        encoded_prompt = urllib.parse.quote(prompt)
        url = f"{self.base_url}/{encoded_prompt}"

        params = {
            "width": 1024,
            "height": 1024,
            "model": self.model,
            "nologo": "true",
            # A random seed avoids Pollinations serving a cached image for a
            # prompt someone else already requested.
            "seed": random.randint(0, 2**31 - 1),
        }
        headers = {}
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"

        try:
            response = requests.get(url, params=params, headers=headers, timeout=90)
        except requests.RequestException as exc:
            raise GenerationError(f"Could not reach Pollinations.AI: {exc}") from exc

        if response.status_code != 200:
            raise GenerationError(
                f"Pollinations image generation failed ({response.status_code}): {response.text[:300]}"
            )

        content_type = response.headers.get("Content-Type", "")
        if "image" not in content_type:
            raise GenerationError(
                f"Pollinations did not return an image (got Content-Type: {content_type})"
            )

        ext = "png" if "png" in content_type else "jpg"
        return response.content, ext

    # Pollinations' free image endpoint only does images
    def generate_video(self, prompt: str):
        raise GenerationError("Pollinations provider does not support video generation")

    def generate_audio(self, prompt: str):
        raise GenerationError("Pollinations provider does not support audio generation")
