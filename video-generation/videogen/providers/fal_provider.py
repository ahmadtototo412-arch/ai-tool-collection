"""fal.ai queue API (fal-client). Fast hosted inference for Kling, MiniMax, Wan, LTX, Veo...
Argument names differ per app: check the app's API tab and pass extras with --param."""
import os

from ..base import VideoRequest, VideoResult, register, require_env, is_url, download

T2V = os.environ.get("FAL_T2V_MODEL", "fal-ai/minimax/video-01")
I2V = os.environ.get("FAL_I2V_MODEL", "fal-ai/minimax/video-01/image-to-video")


@register("fal", env=("FAL_KEY",), kind="cloud-ai",
          summary="fal.ai: fast hosted Kling/MiniMax/Wan/LTX apps by app id")
def generate(req: VideoRequest) -> VideoResult:
    require_env("FAL_KEY")
    import fal_client

    app = req.model or (I2V if req.image else T2V)
    args = {"prompt": req.prompt, **req.extra}
    if req.image:
        args["image_url"] = req.image if is_url(req.image) else fal_client.upload_file(req.image)
    result = fal_client.subscribe(app, arguments=args)
    url = result["video"]["url"]
    download(url, req.out)
    return VideoResult("fal", app, req.out, url)
