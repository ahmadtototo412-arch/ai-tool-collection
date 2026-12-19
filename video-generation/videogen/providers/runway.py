"""Runway API (runwayml SDK). Gen-4.5 plus hosted third-party models (Veo, Kling, Seedance...)."""
import os

from ..base import VideoRequest, VideoResult, register, require_env, is_url, to_data_uri, download

DEFAULT_MODEL = os.environ.get("RUNWAY_MODEL", "gen4.5")
RATIOS = {"16:9": "1280:720", "9:16": "720:1280", "1:1": "960:960"}


@register("runway", env=("RUNWAYML_API_SECRET",), kind="cloud-ai",
          summary="Runway: Gen-4.5 and hosted Veo/Kling/Seedance models, text or image to video")
def generate(req: VideoRequest) -> VideoResult:
    require_env("RUNWAYML_API_SECRET")
    from runwayml import RunwayML

    client = RunwayML()
    model = req.model or DEFAULT_MODEL
    common = dict(model=model, ratio=RATIOS[req.aspect], duration=req.duration, **req.extra)
    if req.prompt:
        common["prompt_text"] = req.prompt
    if req.image:
        image = req.image if is_url(req.image) else to_data_uri(req.image)
        task = client.image_to_video.create(prompt_image=image, **common)
    else:
        task = client.text_to_video.create(**common)
    result = task.wait_for_task_output()
    if result.status != "SUCCEEDED":
        raise RuntimeError(f"Runway failed: {result.status} {getattr(result, 'failure', '')}")
    url = result.output[0]
    download(url, req.out)
    return VideoResult("runway", model, req.out, url)
