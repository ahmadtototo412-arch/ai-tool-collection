"""OpenAI Sora 2 via the official openai SDK (videos API)."""
import os

from ..base import VideoRequest, VideoResult, register, require_env, is_url

DEFAULT_MODEL = os.environ.get("SORA_MODEL", "sora-2")
SIZES = {"16:9": "1280x720", "9:16": "720x1280"}


def _seconds(d: int) -> str:
    return min(("4", "8", "12"), key=lambda s: abs(int(s) - d))


@register("sora", env=("OPENAI_API_KEY",), kind="cloud-ai",
          summary="OpenAI Sora 2: 4/8/12s clips with audio, 16:9 or 9:16")
def generate(req: VideoRequest) -> VideoResult:
    require_env("OPENAI_API_KEY")
    from openai import OpenAI

    if req.aspect not in SIZES:
        raise ValueError("Sora supports 16:9 and 9:16 only")
    if not req.prompt:
        raise ValueError("Sora needs a prompt")
    if req.image and is_url(req.image):
        raise ValueError("Sora needs a local image file for input_reference")

    client = OpenAI()
    model = req.model or DEFAULT_MODEL
    kwargs = dict(prompt=req.prompt, model=model, size=SIZES[req.aspect],
                  seconds=_seconds(req.duration), **req.extra)
    if req.image:
        # Sora requires the reference image to match the output size exactly.
        kwargs["input_reference"] = open(req.image, "rb")
    video = client.videos.create_and_poll(**kwargs)
    if video.status != "completed":
        raise RuntimeError(f"Sora failed: status={video.status} error={getattr(video, 'error', None)}")
    client.videos.download_content(video.id, variant="video").write_to_file(req.out)
    return VideoResult("sora", model, req.out)
