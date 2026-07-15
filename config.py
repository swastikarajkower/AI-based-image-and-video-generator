import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'app.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    GENERATED_FILES_DIR = os.path.join(BASE_DIR, "static", "generated")

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max request size

    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set to True when serving over HTTPS in production
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # --- AI Provider credentials (leave blank to use mock/placeholder generation) ---
    STABILITY_API_KEY = os.environ.get("STABILITY_API_KEY", "")
    STABILITY_API_HOST = os.environ.get("STABILITY_API_HOST", "https://api.stability.ai")

    ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
    ELEVENLABS_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # "Rachel"

    # Pollinations.AI - free image generation, no API key required.
    # Set to "false" to disable and fall back to the mock provider instead.
    POLLINATIONS_ENABLED = os.environ.get("POLLINATIONS_ENABLED", "true").lower() == "true"
    POLLINATIONS_API_TOKEN = os.environ.get("POLLINATIONS_API_TOKEN", "")  # optional
    POLLINATIONS_MODEL = os.environ.get("POLLINATIONS_MODEL", "flux")

    # Coqui TTS - free, local text-to-speech (no API key, runs on your machine).
    # Requires `pip install coqui-tts`. Off by default since it's a heavy install.
    USE_COQUI_TTS = os.environ.get("USE_COQUI_TTS", "false").lower() == "true"
    COQUI_MODEL_NAME = os.environ.get("COQUI_MODEL_NAME", "tts_models/en/ljspeech/vits")

    # Replicate - free-to-start video generation (Stable Video Diffusion).
    REPLICATE_API_TOKEN = os.environ.get("REPLICATE_API_TOKEN", "")

    # Max prompt length accepted from users
    MAX_PROMPT_LENGTH = 1000
