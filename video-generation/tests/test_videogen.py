import json
import shutil
import subprocess
import sys
import types
from unittest import mock

import pytest

from videogen import VideoRequest, PROVIDERS, get_provider
from videogen.cli import main

get_provider("ffmpeg")  # register all


def test_all_providers_registered():
    assert set(PROVIDERS) == {"veo", "sora", "runway", "luma", "replicate", "fal", "ffmpeg"}


def test_request_validation():
    with pytest.raises(ValueError):
        VideoRequest(prompt="x", aspect="4:3")
    with pytest.raises(ValueError):
        VideoRequest()


def test_dry_run(capsys):
    assert main(["runway", "--prompt", "honey", "--aspect", "9:16", "--param", "seed=7", "--dry-run"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["provider"] == "runway" and out["extra"] == {"seed": 7}


def test_missing_key_is_clean_error(monkeypatch, capsys):
    monkeypatch.delenv("RUNWAYML_API_SECRET", raising=False)
    assert main(["runway", "--prompt", "x"]) == 1
    assert "RUNWAYML_API_SECRET" in capsys.readouterr().err


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_ffmpeg_renders_real_video(tmp_path):
    imgs = []
    for i, color in enumerate(["0x1a1a1a", "0xD4AF37", "0x5a3a00"]):
        p = tmp_path / f"{i}.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"color=c={color}:s=800x800", "-frames:v", "1", str(p)], check=True)
        imgs.append(str(p))
    out = tmp_path / "out.mp4"
    req = VideoRequest(prompt="Al Sidr Natural Honey", image=",".join(imgs), aspect="9:16",
                       out=str(out), extra={"per_image": 2, "captions": "Yemen Sidr|Grade A|Since 1986"})
    get_provider("ffmpeg")(req)
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)],
        capture_output=True, text=True, check=True).stdout)
    v = probe["streams"][0]
    assert (v["width"], v["height"]) == (1080, 1920)
    assert abs(float(probe["format"]["duration"]) - (2 * 3 - 0.6 * 2)) < 0.2


# ---- cloud providers: SDKs mocked, so we check the call each one makes ----

def _fake(module_name, **attrs):
    mod = types.ModuleType(module_name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    return mod


def test_runway_text_to_video(monkeypatch, tmp_path):
    monkeypatch.setenv("RUNWAYML_API_SECRET", "k")
    client = mock.MagicMock()
    client.text_to_video.create.return_value.wait_for_task_output.return_value = \
        mock.Mock(status="SUCCEEDED", output=["https://cdn/x.mp4"])
    monkeypatch.setitem(sys.modules, "runwayml", _fake("runwayml", RunwayML=lambda: client))
    with mock.patch("videogen.providers.runway.download") as dl:
        r = get_provider("runway")(VideoRequest(prompt="honey pour", aspect="9:16", out=str(tmp_path / "a.mp4")))
    client.text_to_video.create.assert_called_once_with(model="gen4.5", ratio="720:1280", duration=5,
                                                        prompt_text="honey pour")
    dl.assert_called_once()
    assert r.source_url == "https://cdn/x.mp4"


def test_sora_rounds_seconds_and_sizes(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    client = mock.MagicMock()
    client.videos.create_and_poll.return_value = mock.Mock(status="completed", id="vid_1")
    monkeypatch.setitem(sys.modules, "openai", _fake("openai", OpenAI=lambda: client))
    get_provider("sora")(VideoRequest(prompt="p", aspect="9:16", duration=10, out=str(tmp_path / "s.mp4")))
    kw = client.videos.create_and_poll.call_args.kwargs
    assert kw["size"] == "720x1280" and kw["seconds"] in ("8", "12")
    client.videos.download_content.assert_called_once_with("vid_1", variant="video")


def test_luma_polls_until_complete(monkeypatch, tmp_path):
    monkeypatch.setenv("LUMAAI_API_KEY", "k")
    monkeypatch.setattr("time.sleep", lambda s: None)
    client = mock.MagicMock()
    client.generations.create.return_value = mock.Mock(id="g1", state="queued")
    client.generations.get.return_value = mock.Mock(state="completed", assets=mock.Mock(video="https://v"))
    monkeypatch.setitem(sys.modules, "lumaai", _fake("lumaai", LumaAI=lambda: client))
    with mock.patch("videogen.providers.luma.download"):
        get_provider("luma")(VideoRequest(prompt="p", image="https://img/1.jpg", out=str(tmp_path / "l.mp4")))
    kw = client.generations.create.call_args.kwargs
    assert kw["keyframes"]["frame0"] == {"type": "image", "url": "https://img/1.jpg"}


def test_replicate_and_fal(monkeypatch, tmp_path):
    monkeypatch.setenv("REPLICATE_API_TOKEN", "k")
    monkeypatch.setenv("FAL_KEY", "k")
    rep = _fake("replicate", run=mock.Mock(return_value="https://r/v.mp4"))
    fal = _fake("fal_client", subscribe=mock.Mock(return_value={"video": {"url": "https://f/v.mp4"}}),
                upload_file=mock.Mock())
    monkeypatch.setitem(sys.modules, "replicate", rep)
    monkeypatch.setitem(sys.modules, "fal_client", fal)
    with mock.patch("videogen.providers.replicate_provider.download"), \
         mock.patch("videogen.providers.fal_provider.download"):
        get_provider("replicate")(VideoRequest(prompt="p", image="https://i", out=str(tmp_path / "r.mp4")))
        get_provider("fal")(VideoRequest(prompt="p", out=str(tmp_path / "f.mp4")))
    rep.run.assert_called_once_with("minimax/video-01", input={"prompt": "p", "first_frame_image": "https://i"})
    fal.subscribe.assert_called_once_with("fal-ai/minimax/video-01", arguments={"prompt": "p"})


def test_veo_rejects_square():
    with pytest.raises(ValueError):
        import os
        os.environ.setdefault("GEMINI_API_KEY", "k")
        get_provider("veo")(VideoRequest(prompt="p", aspect="1:1"))
