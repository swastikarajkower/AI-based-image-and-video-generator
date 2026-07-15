class GenerationError(Exception):
    """Raised when a media generation request fails."""
    pass


def get_image_provider(config):
    if config.get("STABILITY_API_KEY"):
        from .stability import StabilityProvider
        return StabilityProvider(config)

    if config.get("POLLINATIONS_ENABLED", True):
        from .pollinations import PollinationsProvider
        return PollinationsProvider(config)

    from .mock import MockProvider
    return MockProvider(config)


def get_video_provider(config):
    if config.get("REPLICATE_API_TOKEN"):
        from .replicate_video import ReplicateVideoProvider
        return ReplicateVideoProvider(config)

    if config.get("STABILITY_API_KEY"):
        from .stability import StabilityProvider
        return StabilityProvider(config)

    from .mock import MockProvider
    return MockProvider(config)


def get_audio_provider(config):
    if config.get("ELEVENLABS_API_KEY"):
        from .elevenlabs import ElevenLabsProvider
        return ElevenLabsProvider(config)

    if config.get("USE_COQUI_TTS", False):
        from .coqui import CoquiTTSProvider
        return CoquiTTSProvider(config)

    from .mock import MockProvider
    return MockProvider(config)
