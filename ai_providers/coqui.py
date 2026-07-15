"""
Free, local text-to-speech via Coqui TTS.

Unlike the other providers, this doesn't call an external API - it runs a
neural TTS model on your own machine (CPU or GPU). That means:
  - No API key, no per-character cost, works offline after the first run.
  - The `coqui-tts` package (~1GB+ with model weights) must be installed,
    and the first request downloads the model (one-time, then cached).
  - Generation is slower than a cloud API, especially on CPU.

The model is loaded once and reused across requests (loading it per-request
would make every generation take 10-30+ seconds just for model load).
"""
import io

from . import GenerationError

_model_cache = {}


def _get_model(model_name: str):
    """Lazily import Coqui TTS and load the model once per process."""
    if model_name in _model_cache:
        return _model_cache[model_name]

    try:
        from TTS.api import TTS  # noqa: N811 - matches package's own casing
    except ImportError as exc:
        raise GenerationError(
            "Coqui TTS is not installed. Run: pip install coqui-tts"
        ) from exc

    try:
        model = TTS(model_name=model_name, progress_bar=False)
    except Exception as exc:  # noqa: BLE001
        raise GenerationError(f"Failed to load Coqui TTS model '{model_name}': {exc}") from exc

    _model_cache[model_name] = model
    return model


class CoquiTTSProvider:
    name = "coqui"

    def __init__(self, config):
        # A fast, good-quality, single-speaker English model. See
        # `TTS --list_models` for alternatives once coqui-tts is installed.
        self.model_name = config.get("COQUI_MODEL_NAME", "tts_models/en/ljspeech/vits")

    def generate_audio(self, prompt: str):
        model = _get_model(self.model_name)
        try:
            import soundfile as sf

            wav = model.tts(text=prompt)
            buf = io.BytesIO()
            sf.write(buf, wav, samplerate=model.synthesizer.output_sample_rate, format="WAV")
            return buf.getvalue(), "wav"
        except GenerationError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise GenerationError(f"Coqui TTS generation failed: {exc}") from exc

    # Coqui TTS only does audio
    def generate_image(self, prompt: str):
        raise GenerationError("Coqui TTS provider does not support image generation")

    def generate_video(self, prompt: str):
        raise GenerationError("Coqui TTS provider does not support video generation")
