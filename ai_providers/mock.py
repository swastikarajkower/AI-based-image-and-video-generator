"""
Mock provider used whenever a real API key isn't configured.
Generates real, playable placeholder files (no external calls, no extra
heavy dependencies) so the whole pipeline can be demoed and tested
end-to-end before real credentials are added.
"""
import io
import math
import struct
import textwrap
import wave
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

from . import GenerationError

PALETTE = [
    (99, 102, 241),   # indigo
    (236, 72, 153),   # pink
    (16, 185, 129),   # emerald
    (245, 158, 11),   # amber
    (59, 130, 246),   # blue
]


def _pick_color(seed_text):
    return PALETTE[sum(map(ord, seed_text)) % len(PALETTE)]


def _draw_placeholder_frame(prompt, width=768, height=768, tag="IMAGE"):
    color = _pick_color(prompt)
    img = Image.new("RGB", (width, height), color=color)
    draw = ImageDraw.Draw(img)

    try:
        font_big = ImageFont.truetype("DejaVuSans-Bold.ttf", 36)
        font_small = ImageFont.truetype("DejaVuSans.ttf", 22)
    except Exception:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()

    draw.text((30, 30), f"[MOCK {tag}]", font=font_big, fill="white")

    wrapped = textwrap.fill(prompt, width=34)
    draw.multiline_text((30, 100), wrapped, font=font_small, fill="white", spacing=8)

    draw.text(
        (30, height - 50),
        datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        font=font_small,
        fill="white",
    )
    return img


class MockProvider:
    """Fallback provider producing placeholder image / gif / wav files."""

    name = "mock"

    def __init__(self, config):
        self.config = config

    def generate_image(self, prompt: str):
        try:
            img = _draw_placeholder_frame(prompt, tag="IMAGE")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue(), "png"
        except Exception as exc:
            raise GenerationError(f"Mock image generation failed: {exc}") from exc

    def generate_video(self, prompt: str):
        """Produces an animated GIF as a lightweight stand-in for video."""
        try:
            frames = []
            for i in range(12):
                frame = _draw_placeholder_frame(
                    prompt, width=512, height=512, tag=f"VIDEO {i + 1}/12"
                )
                frames.append(frame)
            buf = io.BytesIO()
            frames[0].save(
                buf,
                format="GIF",
                save_all=True,
                append_images=frames[1:],
                duration=180,
                loop=0,
            )
            return buf.getvalue(), "gif"
        except Exception as exc:
            raise GenerationError(f"Mock video generation failed: {exc}") from exc

    def generate_audio(self, prompt: str):
        """Generates a short audible tone sequence as a stand-in for speech."""
        try:
            sample_rate = 22050
            duration_per_char = 0.04
            n_chars = max(1, min(len(prompt), 40))
            duration = max(1.5, min(8.0, n_chars * duration_per_char))
            n_samples = int(sample_rate * duration)

            base_freq = 220 + (sum(map(ord, prompt)) % 220)

            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                frames = bytearray()
                for i in range(n_samples):
                    t = i / sample_rate
                    freq = base_freq * (1 + 0.15 * math.sin(2 * math.pi * 0.5 * t))
                    value = int(12000 * math.sin(2 * math.pi * freq * t))
                    frames += struct.pack("<h", value)
                wf.writeframes(bytes(frames))
            return buf.getvalue(), "wav"
        except Exception as exc:
            raise GenerationError(f"Mock audio generation failed: {exc}") from exc
