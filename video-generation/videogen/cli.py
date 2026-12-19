"""Command line: python -m videogen <provider> --prompt ... [--image ...] [--aspect 9:16]"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .base import ASPECTS, PROVIDERS, VideoRequest, get_provider


def _load_dotenv(path: str = ".env") -> None:
    if not os.path.isfile(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _parse_param(p: str):
    k, _, v = p.partition("=")
    try:
        return k, json.loads(v)
    except json.JSONDecodeError:
        return k, v


def main(argv: list[str] | None = None) -> int:
    _load_dotenv()
    get_provider("ffmpeg")  # registers all providers
    ap = argparse.ArgumentParser(prog="videogen", description="Generate a video with any provider.")
    ap.add_argument("provider", nargs="?", choices=sorted(PROVIDERS))
    ap.add_argument("--list", action="store_true", help="list providers and their keys")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--image", help="image path/URL (ffmpeg: folder or comma list)")
    ap.add_argument("--aspect", default="16:9", choices=ASPECTS)
    ap.add_argument("--duration", type=int, default=5)
    ap.add_argument("--model")
    ap.add_argument("--negative-prompt")
    ap.add_argument("--out", default="output.mp4")
    ap.add_argument("--param", action="append", default=[], metavar="KEY=VALUE",
                    help="provider-specific option, repeatable (JSON values allowed)")
    ap.add_argument("--dry-run", action="store_true", help="print the request; call nothing")
    a = ap.parse_args(argv)

    if a.list or not a.provider:
        for name, p in sorted(PROVIDERS.items()):
            keys = ", ".join(p["env"]) or "none"
            ready = "ready" if all(os.environ.get(e) for e in p["env"]) else "needs key"
            print(f"{name:10} {p['kind']:9} [{ready:9}] key: {keys:22} {p['summary']}")
        return 0

    req = VideoRequest(prompt=a.prompt, image=a.image, aspect=a.aspect, duration=a.duration,
                       model=a.model, negative_prompt=a.negative_prompt, out=a.out,
                       extra=dict(_parse_param(p) for p in a.param))
    if a.dry_run:
        print(json.dumps({"provider": a.provider, **req.to_dict()}, indent=2))
        return 0
    try:
        result = get_provider(a.provider)(req)
    except Exception as e:  # surface a clean message, keep exit code non-zero
        print(f"error [{a.provider}]: {e}", file=sys.stderr)
        return 1
    print(f"saved {result.path} ({result.provider}/{result.model})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
