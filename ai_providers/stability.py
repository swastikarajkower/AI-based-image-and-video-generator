"""
Real image + video generation via Stability AI.

Docs:
  - Text-to-image ("Stable Image Core"): POST /v2beta/stable-image/generate/core
  - Image-to-video ("Stable Video Diffusion"): POST /v2beta/image-to-video (async job),
    then poll GET /v2beta/image-to-video/result/{id}

Stability's video model is image-to-video only (there is no public text-to-video
endpoint from Stability at the time of writing), so "video" generation here first
generates a still image from the prompt, then animates that image.
"""
import time

import requests

from . import GenerationError


class StabilityProvider:
    name = "stability"

    def __init__(self, config):
        self.api_key = config.get("STABILITY_API_KEY")
        self.host = config.get("STABILITY_API_HOST", "https://api.stability.ai")
        if not self.api_key:
            raise GenerationError("Stability API key is not configured")

    def _headers(self, accept="image/*"):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": accept,
        }

    def generate_image(self, prompt: str):
        url = f"{self.host}/v2beta/stable-image/generate/core"
        try:
            response = requests.post(
                url,
                headers=self._headers(accept="image/*"),
                files={"none": (None, "")},  # multipart required even w/o files
                data={
                    "prompt": prompt,
                    "output_format": "png",
                },
                timeout=60,
            )
        except requests.RequestException as exc:
            raise GenerationError(f"Could not reach Stability AI: {exc}") from exc

        if response.status_code != 200:
            raise GenerationError(
                f"Stability image generation failed ({response.status_code}): {response.text[:300]}"
            )
        return response.content, "png"

    def generate_video(self, prompt: str):
        # Step 1: turn the prompt into a starting image
        image_bytes, _ext = self.generate_image(prompt)

        # Step 2: kick off image-to-video job
        start_url = f"{self.host}/v2beta/image-to-video"
        try:
            start_resp = requests.post(
                start_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                files={"image": ("frame.png", image_bytes, "image/png")},
                data={"seed": 0, "cfg_scale": 1.8, "motion_bucket_id": 127},
                timeout=60,
            )
        except requests.RequestException as exc:
            raise GenerationError(f"Could not reach Stability AI (video start): {exc}") from exc

        if start_resp.status_code != 200:
            raise GenerationError(
                f"Stability video job failed to start ({start_resp.status_code}): {start_resp.text[:300]}"
            )

        job_id = start_resp.json().get("id")
        if not job_id:
            raise GenerationError("Stability video job did not return an id")

        # Step 3: poll for completion
        result_url = f"{self.host}/v2beta/image-to-video/result/{job_id}"
        max_wait_seconds = 180
        poll_interval = 5
        waited = 0

        while waited < max_wait_seconds:
            try:
                poll_resp = requests.get(
                    result_url,
                    headers={"Authorization": f"Bearer {self.api_key}", "Accept": "video/*"},
                    timeout=60,
                )
            except requests.RequestException as exc:
                raise GenerationError(f"Could not reach Stability AI (video poll): {exc}") from exc

            if poll_resp.status_code == 202:
                time.sleep(poll_interval)
                waited += poll_interval
                continue

            if poll_resp.status_code == 200:
                return poll_resp.content, "mp4"

            raise GenerationError(
                f"Stability video generation failed ({poll_resp.status_code}): {poll_resp.text[:300]}"
            )

        raise GenerationError("Stability video generation timed out")
