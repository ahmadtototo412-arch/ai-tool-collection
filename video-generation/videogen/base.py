"""Shared request/result types, provider registry and helpers."""
from __future__ import annotations

import base64
import mimetypes
import os
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Optional

ASPECTS = ("16:9", "9:16", "1:1")


@dataclass
class VideoRequest:
    prompt: str = ""
    image: Optional[str] = None          # local path or https URL (image-to-video)
    aspect: str = "16:9"
    duration: int = 5                    # seconds; providers round to what they support
    model: Optional[str] = None          # override the provider default
    negative_prompt: Optional[str] = None
    out: str = "output.mp4"
    extra: dict = field(default_factory=dict)  # provider-specific passthrough

    def __post_init__(self) -> None:
        if self.aspect not in ASPECTS:
            raise ValueError(f"aspect must be one of {ASPECTS}")
        if not self.prompt and not self.image:
            raise ValueError("give a prompt, an image, or both")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class VideoResult:
    provider: str
    model: str
    path: str
    source_url: Optional[str] = None


Generator = Callable[[VideoRequest], VideoResult]
PROVIDERS: dict[str, dict] = {}


def register(name: str, env: tuple[str, ...], kind: str, summary: str):
    def deco(fn: Generator) -> Generator:
        PROVIDERS[name] = {"fn": fn, "env": env, "kind": kind, "summary": summary}
        return fn
    return deco


def get_provider(name: str) -> Generator:
    from . import providers, local  # noqa: F401  (imports register everything)
    if name not in PROVIDERS:
        raise KeyError(f"unknown provider '{name}'. Choose from: {', '.join(sorted(PROVIDERS))}")
    return PROVIDERS[name]["fn"]


def require_env(*names: str) -> None:
    missing = [n for n in names if not os.environ.get(n)]
    if missing:
        raise RuntimeError(f"missing environment variable(s): {', '.join(missing)} (see .env.example)")


def is_url(value: str) -> bool:
    return value.startswith(("http://", "https://"))


def to_data_uri(path: str) -> str:
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(Path(path).read_bytes()).decode()}"


def download(url: str, out: str) -> str:
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "videogen/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r, open(out, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    return out
