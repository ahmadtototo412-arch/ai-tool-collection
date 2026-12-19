"""Replicate: one client for hundreds of open and commercial video models
(MiniMax/Hailuo, Kling, Wan, Seedance, LTX, Hunyuan...). Input keys differ per model:
check the model's API page and pass extras with --param key=value."""
import os

from ..base import VideoRequest, VideoResult, register, require_env, is_url, download

DEFAULT_MODEL = os.environ.get("REPLICATE_VIDEO_MODEL", "minimax/video-01")


@register("replicate", env=("REPLICATE_API_TOKEN",), kind="cloud-ai",
          summary="Replicate: any hosted video model (MiniMax, Kling, Wan, LTX...) by slug")
def generate(req: VideoRequest) -> VideoResult:
    require_env("REPLICATE_API_TOKEN")
    import replicate

    model = req.model or DEFAULT_MODEL
    extra = dict(req.extra)
    image_key = extra.pop("image_key", "first_frame_image")  # minimax/video-01 key
    inputs = {"prompt": req.prompt, **extra}
    if req.image:
        inputs[image_key] = req.image if is_url(req.image) else open(req.image, "rb")
    output = replicate.run(model, input=inputs)
    item = output[0] if isinstance(output, list) else output
    url = str(getattr(item, "url", item))
    download(url, req.out)
    return VideoResult("replicate", model, req.out, url)
