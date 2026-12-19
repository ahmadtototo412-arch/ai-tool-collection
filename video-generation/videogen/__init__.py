"""videogen: one interface over every video generator in this collection."""
from .base import VideoRequest, VideoResult, PROVIDERS, get_provider

__all__ = ["VideoRequest", "VideoResult", "PROVIDERS", "get_provider"]
