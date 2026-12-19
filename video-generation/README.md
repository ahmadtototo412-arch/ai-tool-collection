# Video generation

Every way this collection can make a video, behind one command:

```bash
python -m videogen <provider> --prompt "..." [--image photo.jpg] [--aspect 9:16] --out clip.mp4
```

| Provider | Type | What it makes | Input | Key |
|---|---|---|---|---|
| `ffmpeg` | Local, free | Product-photo video: Ken Burns zoom, crossfades, captions, music | Folder or list of photos | none |
| `remotion-template/` | Local, free | Branded promo written in code (React), with correct Arabic text | Props (name, price, badges, image) | none |
| `veo` | Cloud AI | Google Veo: cinematic clips with sound, 16:9 or 9:16 | Text, optional image | `GEMINI_API_KEY` |
| `sora` | Cloud AI | OpenAI Sora 2: 4, 8 or 12 s clips with audio | Text, optional image | `OPENAI_API_KEY` |
| `runway` | Cloud AI | Runway Gen-4.5, plus Veo, Kling, Seedance and others hosted by Runway | Text or image | `RUNWAYML_API_SECRET` |
| `luma` | Cloud AI | Luma Ray 2: 5 or 9 s clips, loops | Text, image URL | `LUMAAI_API_KEY` |
| `replicate` | Cloud AI | Any video model on Replicate (MiniMax, Kling, Wan, LTX...) | Text, image | `REPLICATE_API_TOKEN` |
| `fal` | Cloud AI | Any video app on fal.ai (MiniMax, Kling, Wan...) | Text, image | `FAL_KEY` |

The cloud providers bill per generated second. Check each provider's current pricing before you run a batch.

## Setup

```bash
cd video-generation
pip install -r requirements.txt   # or only the SDKs you need
cp .env.example .env              # add the keys you have
python -m videogen --list         # shows which providers are ready
```

FFmpeg must be installed (`apt install ffmpeg` / `brew install ffmpeg`).

## Examples

```bash
# Free: a 9:16 reel from product photos, one caption per photo, with music
python -m videogen ffmpeg --image ./photos/yemen-sidr --aspect 9:16 \
  --prompt "Al Sidr Natural Honey" \
  --param "captions=Yemen Sidr Osaimy|ADAFSA Grade A|Since 1986" \
  --param per_image=3 --param audio=./music.mp3 --out reels/osaimy.mp4

# Animate a product photo (image-to-video)
python -m videogen runway --image ./photos/osaimy-500g.jpg --aspect 9:16 --duration 5 \
  --prompt "slow dolly-in, golden honey drips from a wooden dipper, dark luxury studio light"

# Text-to-video with sound
python -m videogen veo --aspect 16:9 \
  --prompt "Macro shot of thick amber honey pouring onto honeycomb, warm side light, black background"

# Any Replicate model: pass its own input keys with --param
python -m videogen replicate --model kwaivgi/kling-v2.1 --image https://.../jar.jpg \
  --param image_key=start_image --param duration=5 --prompt "camera orbits the jar"

# Check a request without calling the API
python -m videogen sora --prompt "..." --aspect 9:16 --dry-run
```

Model IDs change often. Each provider has a default you can override with `--model` or the env vars in `.env.example`.

### Remotion template

```bash
cd remotion-template
npm install
npm run studio        # live preview in the browser
npm run render        # out/promo-9x16.mp4 (1080x1920)
npm run render:square # out/promo-1x1.mp4
```

Edit `promoDefaults` in `src/ProductPromo.tsx`, or pass `--props=props.json` per SKU to render one video per product.

## Python use

```python
from videogen import VideoRequest, get_provider

result = get_provider("runway")(VideoRequest(prompt="honey pour", aspect="9:16", out="clip.mp4"))
print(result.path)
```

## Which tool for which job

| Job | Use |
|---|---|
| A video for each of the 58 SKUs (Shopify, Amazon, Noon) | `ffmpeg` or Remotion in a loop over the catalogue. Free and consistent |
| Bilingual branded promo with price and certifications | Remotion (Chromium shapes Arabic; FFmpeg captions do not) |
| Meta and Instagram reels with cinematic motion | `runway` or `veo` image-to-video from real product photos, 9:16 |
| Trying several models on one prompt | `replicate` or `fal` |

## Compliance check before publishing

- Prompts and captions must not make health or medical claims. Use only factual claims you can support: ADAFSA Grade A, origin, year established, weight.
- An AI clip must not show a product, jar, label or certificate that differs from the real one. Animate real product photos (image-to-video) rather than generating the jar from text.
- Some platforms require AI-generated ads to be labelled. Check the rules of each channel before running ads.

## Tests

```bash
pytest tests   # 10 tests: real FFmpeg render + each cloud provider with its SDK mocked
```

The cloud tests check the request each provider sends. They do not call the paid APIs.
