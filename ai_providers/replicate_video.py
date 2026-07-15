"""
Free-to-start video generation via Replicate (Stable Video Diffusion).

Replicate gives new accounts a small amount of free credit, then bills
per-second of model runtime after that - easiest path for students to test
real video generation without setting up their own GPU.

Stable Video Diffusion is image-to-video, so this first generates a starting
image (via Pollinations, no key required) and then animates it.
"""
import io

import requests

from . import GenerationError
from .pollinations import PollinationsProvider

SVD_MODEL = (
    "stability-ai/stable-video-diffusion:"
    "3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438"
)


class ReplicateVideoProvider:
    name = "replicate"

    def __init__(self, config):
        self.api_token = config.get("REPLICATE_API_TOKEN")
        if not self.api_token:
            raise GenerationError("Replicate API token is not configured")
        self.config = config

    def generate_video(self, prompt: str):
        try:
            import replicate
        except ImportError as exc:
            raise GenerationError(
                "The 'replicate' package is not installed. Run: pip install replicate"
            ) from exc

        # Step 1: turn the prompt into a starting frame (Pollinations, no key needed)
        image_provider = PollinationsProvider(self.config)
        image_bytes, image_ext = image_provider.generate_image(prompt)

        # Replicate needs a URL or a file-like object for image inputs
        image_file = io.BytesIO(image_bytes)
        image_file.name = f"frame.{image_ext}"

        client = replicate.Client(api_token=self.api_token)

        try:
            output = client.run(
                SVD_MODEL,
                input={
                    "input_image": image_file,
                    "video_length": "25_frames_with_svd_xt",
                    "sizing_strategy": "maintain_aspect_ratio",
                    "motion_bucket_id": 127,
                    "fps": 6,
                },
            )
        except Exception as exc:  # noqa: BLE001
            raise GenerationError(f"Replicate video generation failed: {exc}") from exc

        # `output` is typically a URL (str) or a FileOutput object depending
        # on replicate client version - handle both.
        video_url = str(output[0]) if isinstance(output, list) else str(output)

        try:
            video_resp = requests.get(video_url, timeout=120)
        except requests.RequestException as exc:
            raise GenerationError(f"Could not download generated video: {exc}") from exc

        if video_resp.status_code != 200:
            raise GenerationError(f"Failed to download generated video ({video_resp.status_code})")

        return video_resp.content, "mp4"

    # This provider only handles video (image generation is delegated to
    # Pollinations internally, not exposed as a separate capability here)
    def generate_image(self, prompt: str):
        raise GenerationError("Replicate video provider does not support standalone image generation")

    def generate_audio(self, prompt: str):
        raise GenerationError("Replicate video provider does not support audio generation")
