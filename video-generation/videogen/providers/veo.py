"""Google Veo via the Gemini API (google-genai SDK). Text- and image-to-video, native audio."""
import os
import time

from ..base import VideoRequest, VideoResult, register, require_env, is_url

DEFAULT_MODEL = os.environ.get("VEO_MODEL", "veo-3.1-generate-preview")


@register("veo", env=("GEMINI_API_KEY",), kind="cloud-ai",
          summary="Google Veo (Gemini API): cinematic 8s clips with sound, 16:9 or 9:16")
def generate(req: VideoRequest) -> VideoResult:
    require_env("GEMINI_API_KEY")
    from google import genai
    from google.genai import types

    if req.aspect == "1:1":
        raise ValueError("Veo supports 16:9 and 9:16 only")
    if req.image and is_url(req.image):
        raise ValueError("Veo needs a local image file; download the URL first")

    client = genai.Client()  # reads GEMINI_API_KEY
    model = req.model or DEFAULT_MODEL
    op = client.models.generate_videos(
        model=model,
        prompt=req.prompt or None,
        image=types.Image.from_file(location=req.image) if req.image else None,
        config=types.GenerateVideosConfig(
            aspect_ratio=req.aspect,
            negative_prompt=req.negative_prompt,
            **req.extra,
        ),
    )
    while not op.done:
        time.sleep(10)
        op = client.operations.get(op)
    if op.error:
        raise RuntimeError(f"Veo failed: {op.error}")
    videos = (op.response.generated_videos or []) if op.response else []
    if not videos:
        raise RuntimeError("Veo returned no video (likely blocked by its safety filter; rephrase the prompt)")
    client.files.download(file=videos[0].video)
    videos[0].video.save(req.out)
    return VideoResult("veo", model, req.out)
