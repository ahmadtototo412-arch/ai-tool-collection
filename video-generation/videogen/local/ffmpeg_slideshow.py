"""Product-photo video with FFmpeg: Ken Burns zoom on each photo, crossfades,
optional captions and music. Free, offline, deterministic, so it suits bulk
catalogue videos (one per SKU) and marketplace listings.

Note: FFmpeg drawtext does not shape Arabic script. Burn Arabic captions in a
design tool, or use the Remotion template, which renders text in Chromium.
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
from pathlib import Path

from ..base import VideoRequest, VideoResult, register

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
FPS = 30
FADE = 0.6
FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
)


def _images(spec: str) -> list[str]:
    if os.path.isdir(spec):
        files = sorted(f for ext in ("jpg", "jpeg", "png", "webp")
                       for f in glob.glob(os.path.join(spec, f"*.{ext}")))
    else:
        files = [s.strip() for s in spec.split(",") if s.strip()]
    if not files:
        raise ValueError(f"no images found in '{spec}'")
    for f in files:
        if not os.path.isfile(f):
            raise FileNotFoundError(f)
    return files


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def build_command(images: list[str], out: str, aspect: str = "9:16", per_image: float = 3.0,
                  captions: list[str] | None = None, title: str = "", audio: str | None = None,
                  font: str | None = None) -> list[str]:
    w, h = SIZES[aspect]
    frames = int(per_image * FPS)
    font = font or next((f for f in FONT_CANDIDATES if os.path.isfile(f)), None)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for img in images:
        cmd += ["-loop", "1", "-t", str(per_image), "-i", img]
    if audio:
        cmd += ["-i", audio]

    parts = []
    for i in range(len(images)):
        zoom_in = i % 2 == 0  # alternate zoom direction for movement
        z = "min(zoom+0.0012,1.12)" if zoom_in else "if(eq(on,0),1.12,max(zoom-0.0012,1.0))"
        chain = (f"[{i}:v]scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
                 f"crop={w*2}:{h*2},zoompan=z='{z}':d={frames}:"
                 f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={FPS},"
                 f"setsar=1,format=yuv420p")
        cap = (captions[i] if captions and i < len(captions) else "").strip()
        if cap and font:
            chain += (f",drawtext=fontfile='{font}':text='{_escape(cap)}':fontcolor=white:"
                      f"fontsize={int(h*0.035)}:box=1:boxcolor=black@0.45:boxborderw=24:"
                      f"x=(w-text_w)/2:y=h*0.82")
        parts.append(chain + f"[v{i}]")

    last = "v0"
    offset = per_image - FADE
    for i in range(1, len(images)):
        parts.append(f"[{last}][v{i}]xfade=transition=fade:duration={FADE}:offset={offset:.2f}[x{i}]")
        last = f"x{i}"
        offset += per_image - FADE
    if title and font:
        parts.append(f"[{last}]drawtext=fontfile='{font}':text='{_escape(title)}':fontcolor=#D4AF37:"
                     f"fontsize={int(h*0.05)}:x=(w-text_w)/2:y=h*0.1:"
                     f"enable='lt(t,{per_image:.1f})'[final]")
        last = "final"

    total = per_image * len(images) - FADE * (len(images) - 1)
    cmd += ["-filter_complex", ";".join(parts), "-map", f"[{last}]"]
    if audio:
        cmd += ["-map", f"{len(images)}:a", "-af", f"afade=t=out:st={max(total-1.5,0):.2f}:d=1.5",
                "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-r", str(FPS), out]
    return cmd


@register("ffmpeg", env=(), kind="local",
          summary="FFmpeg slideshow: product photos -> Ken Burns video with captions/music, free")
def generate(req: VideoRequest) -> VideoResult:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH (apt install ffmpeg / brew install ffmpeg)")
    if not req.image:
        raise ValueError("ffmpeg needs --image: a folder of photos or a comma-separated list")
    images = _images(req.image)
    captions = req.extra.get("captions")
    if isinstance(captions, str):
        captions = captions.split("|")
    per_image = float(req.extra.get("per_image", max(req.duration / len(images), 1.5)))
    Path(req.out).parent.mkdir(parents=True, exist_ok=True)
    cmd = build_command(images, req.out, req.aspect, per_image, captions,
                        title=req.prompt, audio=req.extra.get("audio"))
    subprocess.run(cmd, check=True)
    return VideoResult("ffmpeg", "local", req.out)
