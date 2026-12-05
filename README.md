# Sapphire Video Engine

An open-source, local-first engine for turning a reference ad format and a product kit into reviewable supplement video variants. Built inside Sapphire UGC Video Studio for Sapphire Lead, including Amazon-only brands.

**MVP:** Python CLI, local web UI, Gemini reference analysis, deterministic variant matrices, pre-spend supplement text checks, exact packaging overlays, Meta 9:16 / Amazon listing 16:9 presets, fal LTX video backgrounds, ElevenLabs narration, and per-batch cost estimates and receipts. Default batch: 20; supported range: 1–200 unique combinations.

This is an engineering MVP, not evidence of advertising performance. Local demos are silent packshot slides with fictional products. Live provider adapters have mocked contract tests; live paid generation requires your keys and has not been verified in this implementation session. Outputs are **never marked publish-ready** automatically.

## Five-minute local quickstart

Requires Python 3.9+ and internet for dependency installation. FFmpeg is supplied by `imageio-ffmpeg`; no separate FFmpeg install is needed. The first render can take longer on slower machines.

```bash
git clone https://github.com/contactsalehinahmedpolin-collab/sapphire-ugc-video-studio.git
cd sapphire-ugc-video-studio
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'

# No API keys, no provider spend: creates sample product + 10 preview MP4s.
python scripts/demo_engine.py

# In another terminal, or after the demo finishes:
sapphire-video serve
```

Open [the local UI](http://127.0.0.1:8765). Its default input paths point at the generated demo kit. Click **Estimate batch**, then **Render batch**. The sample matrix has 20 combinations. Use a new output directory when changing inputs or resolution. The UI supports estimation/rendering of reviewed JSON inputs; reference analysis is currently CLI-only. Local files are supplied as workspace paths, not browser uploads.

If your system font is not detected, pass `--font /path/to/a/licensed-font.ttf` to the demo. The script copies that font into the **ignored local outputs** only. No third-party font is redistributed by this repository.

```bash
# Amazon listing geometry, or a full-size render:
python scripts/demo_engine.py --preset amazon --out outputs/amazon-demo
python scripts/demo_engine.py --count 20 --full-resolution --out outputs/full-demo

python -m pytest -q
```

## Inputs and flow

1. Analyze a reference video file or direct HTTPS media URL, or author a template manually. Review `template.json`; machine analysis can miss cuts or hallucinate transcripts. Use material you have permission to analyze/reuse.
2. Supply `product.json`: name, exact local packaging image(s), canonical Amazon product URL, approved claim strings, logo, font and colors. Asset paths resolve relative to this JSON file.
3. Supply `matrix.json`: hooks × approved claim angles × fictional actor descriptions × CTAs. Only safe-library copy or exact approved claims can enter a script. No copied source-ad claims or invented endorsements.
4. Estimate. Review the per-variant reports. Render locally or explicitly select paid mode.
5. Inspect every video, voice, label, disclosure and claim substantiation before uploading anywhere.

The demo writes editable example JSON to `outputs/demo/inputs/`. The product and claims are **fictional fixtures, not substantiated commercial claims**, and the Amazon URL is a non-listing placeholder. Replace them before creating real marketing assets.

Example product structure (paths must exist):

```json
{
  "name": "Your Product",
  "images": ["pack-front.png"],
  "amazon_url": "https://www.amazon.com/dp/YOURASIN00",
  "approved_claims": ["Helps support daily energy."],
  "brand": {
    "logo": "logo.png", "font": "brand.ttf",
    "background": "#102B32", "foreground": "#FFFFFF", "accent": "#B8E6CF"
  }
}
```

Claims need your substantiation and approval. Their presence in this file is not proof. Images/logo/font must be licensed for your use; image labels need manual review too. The renderer preserves the image content and aspect ratio while scaling it to fit. Packaging is never passed to a generative video model.

Template schema is in `sapphire_video/models.py`. A version-1 template includes `name`, `duration`, and ordered contiguous `scenes` with `start`, `duration`, `slot`, `visual`, `reference_caption`, `reference_voiceover`, and `actor`. Slots: `hook`, `product`, `benefit`, `cta`. The first hook must last at most 2 seconds; the final scene must be a CTA. Total duration: at most 60 seconds. Paid scenes: at most 10 seconds. Original copy is retained only as reference evidence; the slot renderer uses approved replacement text.

```bash
sapphire-video validate-template outputs/demo/inputs/template.json

# Dry-run is the default: JSON reports only, no provider calls.
sapphire-video batch \
  --product outputs/demo/inputs/product.json \
  --template outputs/demo/inputs/template.json \
  --matrix outputs/demo/inputs/matrix.json \
  --count 20 --preset meta --out outputs/my-batch

# Repeat the identical command with --render to render locally.
# Add --preview for one-third-size output; use a fresh directory if changing it.
```

## Bring your own keys

```bash
cp .env.example .env
# Edit .env locally. Never commit it or paste keys into the UI.
cp examples/rates.json examples/my-rates.json
# Set your current USD rates and configured=true. Do not commit private configuration.
```

Only the selected `.env` file is read. Ambient shell keys are deliberately ignored. `--env /path/to/.env` is a **global option before the command**. Keys are never included in plans, reports or browser responses. Providers receive the material needed for their job: Gemini receives the compressed reference video; fal receives scene/actor descriptions; ElevenLabs receives the replacement spoken text. Review each provider's retention/usage terms.

- **Analysis:** `GEMINI_API_KEY`, optionally `GEMINI_MODEL` (default `gemini-2.5-flash`).
- **Video:** `FAL_KEY`, fixed initial adapter `fal-ai/ltx-2.3/text-to-video`.
- **Voice:** `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` you are authorized to use. No voice cloning.
- **Image:** locked local image adapter; generative packaging/image generation is intentionally absent.

Provider interfaces and registries are in `sapphire_video/providers.py`. Add an adapter there without changing template or compliance code. Local mode needs none of these keys.

```bash
# Paid reference analysis. Use a file or a direct public HTTPS video URL.
sapphire-video analyze reference.mp4 --out outputs/reference/template.json \
  --rates examples/my-rates.json --allow-paid --max-cost-usd 1

# Review/edit the resulting template before rendering.
# Paid render: a missing key/rate/cap or failed text gate prevents provider calls.
sapphire-video batch \
  --product outputs/demo/inputs/product.json \
  --template outputs/reference/template.json \
  --matrix outputs/demo/inputs/matrix.json \
  --count 20 --preset meta --mode paid \
  --rates examples/my-rates.json --max-cost-usd 25 \
  --out outputs/paid-batch --render
```

The caps above are **example operator limits**, not vendor quotes. Enter actual rates in your rates file before using paid mode. Product-page links (including Amazon) identify the destination; the engine does not scrape listing claims or images. Reference URLs must point directly to public media: no YouTube/TikTok/social page downloader. Files normalize to MP4 before analysis; reference ads must be 4–60 seconds and under 80 MB, compressed input under 18 MB.

## Compliance and review

The gate extends the existing studio's regex rules and the static factory's reference-isolation principle. It blocks recognized disease/treat/cure language, guarantees, testimonial assertions and before/after wording, including several Unicode obfuscations. Even an approved claim cannot override a prohibited pattern. All benefit angles must exactly match an approved claim. Claims must use support language. Generic hooks/CTAs are a fixed conservative library in `models.py`.

Every rendered scene includes **“AI-generated creative. Not a customer testimonial.”** The footer is not a substitute for any destination-specific disclosure requirements. A passing text gate cannot assess the truth of claims, all euphemisms, generated actors' behavior, implied visual claims, label text, or current legal/platform requirements. Generated assets remain quarantined for human review. Nothing is uploaded or published.

Two presets currently control geometry: Meta 1080×1920 and Amazon listing 1920×1080, 24fps H.264 MP4. These are **not certifications of platform acceptance**. Template timing is preserved; captions use the engine's readable fixed layout rather than cloning reference typography/transitions. In paid mode, backgrounds are generated per scene and trimmed to the template. Actor consistency across scenes is not guaranteed. Overlong narration is rejected rather than silently cut.

## Costs, outputs and resume

Each batch directory contains:

```text
plan.json                 # locked inputs, asset SHA-256s, scripts, estimates
batch.json                # rendered/rejected/failed counts and batch estimate
costs.jsonl               # paid attempts + render events; actual paid USD is unknown
video-001/
  script.json
  compliance.json         # text gate + mandatory human review, publish_ready=false
  video.mp4               # only when rendering succeeds
  render.json             # dimensions, duration, estimated/actual cost status
  error.json              # sanitized failure, if any
  video-job-00.json        # provider job receipt (paid mode)
```

Estimates use **your rates**. Video cost uses provider duration buckets (6/8/10 seconds per scene), not just trimmed output length; voice cost uses characters. Actual paid charges are `null` until reconciled with invoices. Analysis attempts have a separate sibling `.costs.jsonl`; analysis cost is excluded from render estimates. Submission/uncertain events are the billable estimates; render events are marked non-billable summaries to avoid double counting. Local mode records zero external provider cost, excluding electricity/computer time.

The maximum cost check bounds the planned estimate, not vendor billing. Repeated or ambiguous calls, vendor minimums, taxes, price changes and failures can cost more. A successful batch has per-video estimates and a batch total; a failed request retains its estimated billable attempt without inventing an actual charge.

Rerun with identical inputs and output directory to reuse finished clips and saved video job IDs. Inputs, resolution and asset hashes are locked. A `.batch.lock` prevents concurrent workers in one directory; after a crash, confirm the worker is stopped before removing a stale lock. Ambiguous submissions leave `.pending` markers and stop automatic retry. Reconcile the provider dashboard before manually clearing a marker. Voice has no automatic retry. Do not delete a batch directory containing unresolved paid jobs.

The UI binds only to `127.0.0.1`, checks Host/Origin and session tokens, and restricts paths to the launch workspace. It is a trusted local tool, not a multi-user or internet-facing service. Restarting loses UI status but preserves batch files; inspect those before retrying.

## CI definition

`docs/ci/test.yml` contains a GitHub Actions definition for Python 3.9/3.12 tests and a local render smoke check. It is **inactive**: the credential used to open this PR lacks GitHub's `workflow` scope. A repository owner with workflow write permission can move it to `.github/workflows/test.yml`. Local tests and renders were run; no hosted CI success is claimed.

## Roadmap and limits

- Live paid-provider integration verification with a reviewed real product and explicit spend approval.
- Automated visual/voice QA scoring and reject queues; today only input, text, timing and media checks exist.
- More flexible reviewed hook libraries, caption styles and reference transitions.
- Amazon Sponsored Brands, TikTok, and 1:1 presets; no automatic policy certification.
- Persistent UI job management, uploads/reference analysis controls, winning-format library.
- Provider invoice reconciliation, controlled parallelism and stronger actor consistency.

No performance statistics, testimonials or campaign results are claimed by this repository.

## Reuse and license

MIT; see [LICENSE](LICENSE). Existing skill installers, templates and prior workflow remain available. This implementation reuses the studio's pre-spend claim-check approach and packaging/QA guidance, and the sibling `sapphire-static-ad-factory`'s reference isolation and per-creative records. It does not incorporate Hypit code. Provider APIs and model outputs have their own terms.

The original studio foundation attribution is retained in LICENSE and [docs/LEGACY-STUDIO.md](docs/LEGACY-STUDIO.md).
