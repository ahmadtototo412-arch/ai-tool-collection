"""Luma Dream Machine (lumaai SDK): Ray 2 models."""
import os
import time

from ..base import VideoRequest, VideoResult, register, require_env, is_url, download

DEFAULT_MODEL = os.environ.get("LUMA_MODEL", "ray-2")


@register("luma", env=("LUMAAI_API_KEY",), kind="cloud-ai",
          summary="Luma Ray 2: 5s/9s clips, loops, keyframe from an image URL")
def generate(req: VideoRequest) -> VideoResult:
    require_env("LUMAAI_API_KEY")
    from lumaai import LumaAI

    client = LumaAI()  # reads LUMAAI_API_KEY
    model = req.model or DEFAULT_MODEL
    kwargs = dict(model=model, aspect_ratio=req.aspect,
                  duration="9s" if req.duration > 7 else "5s", **req.extra)
    if req.prompt:
        kwargs["prompt"] = req.prompt
    if req.image:
        if not is_url(req.image):
            raise ValueError("Luma keyframes need a public image URL (upload the photo first)")
        kwargs["keyframes"] = {"frame0": {"type": "image", "url": req.image}}
    gen = client.generations.create(**kwargs)
    while gen.state not in ("completed", "failed"):
        time.sleep(5)
        gen = client.generations.get(id=gen.id)
    if gen.state == "failed":
        raise RuntimeError(f"Luma failed: {gen.failure_reason}")
    download(gen.assets.video, req.out)
    return VideoResult("luma", model, req.out, gen.assets.video)
