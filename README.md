# Sapphire Supplement Ad Engine

A local, open-source CLI for supplement brands selling mostly on Amazon—and the agencies and coding agents serving them. Turn a licensed, proven ad **format** plus one reviewed brand kit into 30–200 planned variants, prompt packs, branded edits and platform exports. Performance of the included formats: **UNKNOWN**.

Python 3.11+, standard library and FFmpeg/ffprobe. No web UI, database or autonomous agents. No runtime Python dependencies; Whisper transcription and Pillow demo-asset regeneration are optional extras.

## Browser studio

[Open Sapphire Studio](https://sapphire-ad-engine-demo-review.editor-sapphirelead.chatgpt.site) — private to the owning ChatGPT account. No terminal is needed for the browser workflow. Create/save a brand kit, plan variants, render local product MP4s, review outputs and download files. Paid AI generation is disabled. See [browser source and setup](studio-web/README.md).

## Three-command quickstart

From this repository's root, with `python3` pointing to Python 3.11+ and FFmpeg/ffprobe installed (on Polin’s Mac, use `/opt/homebrew/bin/python3.12` if needed):

```bash
python3 -m pip install -e .
sae plan --format talking-head-ugc --kit examples/demo-brand/brand_kit.yaml --n 10 --out outputs/demo-plan
sae render --plan outputs/demo-plan/variants.json --backend prompt-pack --out outputs/demo-pack
```

This writes **10 prompt packs, not finished videos**. No key or API spend is involved. The checked-in fictional example is also under `examples/demo-brand/`. To use a virtual environment first: `python3 -m venv .venv`, then activate it. On macOS use `brew install ffmpeg-full` and put its bin directory on PATH; the minimal `ffmpeg` formula may lack `drawtext`. On Ubuntu: `sudo apt-get install ffmpeg`. `FFMPEG_BIN` and `FFPROBE_BIN` can select explicit binaries.

For production use `--n 30` through `--n 200`. Planning refuses insufficient combinations after dedupe; it does not pad the batch with duplicates. The demonstration kit has enough combinations for 200, but its claims and assets are fictional fixtures, **not approved real marketing material**.

## What is different

- **Compliance gate v2:** shared legacy claim rules plus disease terms, exact/explicitly reviewed claims, AI testimonial guard, full structure/function disclaimer and 2.0–2.7 words/sec pacing. Generation stops on failure.
- **Real packshot overlay:** source PNGs are composited by FFmpeg. Generative models never receive packaging as an image reference. A matching plan locks brand assets by SHA-256.
- **Amazon presets:** both Sponsored Brands orientations and listing geometry, alongside Meta and TikTok.
- **Cost honesty:** operator-edited rates, required approval for paid execution, resumable receipts and an append-only attempt ledger. Actual vendor charges remain UNKNOWN until reconciled.
- **Measured QA:** specifications, boundary black frames, sampled letterboxing, loudness, independent caption/transcript comparison, compositor packshot provenance, and contact sheets. A human still approves delivery.

## Formats and brand kits

Five templates live in `formats/*.yaml`, each with a `*.README.md` explaining its creative rationale without performance numbers:

| Format | Structure |
| --- | --- |
| `talking-head-ugc` | A fictional presenter explains one idea directly |
| `problem-solution` | Routine friction followed by a practical introduction |
| `ingredient-explainer` | Close detail with supplied ingredient facts |
| `routine-pov` | A sequential everyday process |
| `comparison-split` | Procedural or factual comparisons; no body transformations |

A format includes `id`, `name`, `aspect`, `duration_s`, all eight `slots`, timed `shots`, and `caption_style`. Slots are `hook_line`, `problem_line`, `product_shot`, `benefit_line`, `social_proof_line`, `cta_line`, `avatar`, `broll`. The demo's `social_proof_line` states that it is a fictional demonstration; the engine never fabricates customer proof. Edit timing from your licensed winning reference; **automatic reference-ad extraction is not included**.

`.yaml` files deliberately use the **JSON subset of YAML 1.2** so Python's standard library can parse them safely. Use braces, quoted keys and JSON arrays as shown in the fixtures; arbitrary YAML syntax/tags/anchors are not supported. This applies to formats, `brand_kit.yaml` and `pricing.yaml`.

Copy `examples/demo-brand/brand_kit.yaml` and replace its assets and copy. Required fields include:

- `name`, hex `colors` (`background`, `foreground`, `accent`), `fonts.primary`, `logo`, real PNG `packshots`;
- `approved_claims`, `banned_words`, `required_disclaimer`, `product_facts`;
- reviewed `hooks`, `ctas`, `problem_line`, `product_line`, `social_proof_line`, optional `broll`;
- `avatars_are_ai: true`, and `avatars` with unique IDs, descriptions and `is_ai: true`.

Paths resolve relative to the kit. Use a licensed local font file for production. `system:Sans` is an explicit portable demo fallback; paid execution locks the selected font hash. Keep the foreground/background contrast at least 4.5:1. A format can support several aspects; assembly selects one.

Benefit text must exactly match an approved claim or an explicit `claim_paraphrases` entry:

```json
{"source": "An exact claim already in approved_claims", "approved_text": "A separately human-reviewed paraphrase"}
```

The engine does not guess that two health claims mean the same thing. Similarity is used **only to remove near-identical matrix lines**, with token Jaccard >0.8. Scripts combine hooks × claim angles × AI actors × CTAs deterministically. Brand kit edits, changed asset hashes or changed execution settings require a new plan/output directory.

## Gate, estimate, approve, render

```bash
sae gate --plan outputs/demo-plan/variants.json --out outputs/gate
sae estimate --plan outputs/demo-plan/variants.json --pricing pricing.yaml

# After a human reviews the actual estimate and explicitly approves the amount:
sae render --plan outputs/demo-plan/variants.json --backend fal \
  --pricing pricing.yaml --approve-cost 25 --out outputs/fal-batch
```

`25` is an **example approval cap, not a price quote**. Set your current positive rates and `configured: true` in a private copy of `pricing.yaml`; pass that file with `--pricing`. Missing rates display JSON `null` / UNKNOWN, never free generation. Set `FAL_KEY` in your process environment using your normal secret manager. The engine does not read `.env`, accept keys in kits, or print credentials. Do not paste keys into chat or commit them.

| Backend | Behavior |
| --- | --- |
| `prompt-pack` | Writes one prompt per image, clip and narration plus script/reference manifests; no API calls |
| `fal` | FLUX schnell unbranded start image → LTX 2.3 image-to-video → ElevenLabs multilingual-v2 narration via REST |
| `higgsfield` | Writes a manual MCP handoff stub and prompts; discovers/executes no MCP tools and spends nothing |

Images are unbranded scene references, never packaging. Clip duration is rounded to the provider's 6/8/10-second buckets for estimation. Narration units are characters. The Higgsfield estimate is an operator scenario; actual MCP models, credits and prices must be checked manually. Prompt-pack USD 0 covers file writing only; subsequent manual generation cost is UNKNOWN. Providers receive background descriptions/images or narration text; review their terms and retention practices. Live fal calls have **not** been verified in this development run; tests mock provider contracts.

`ledger.csv` records `variant_id, backend, model, units, usd, timestamp` plus event/job/actual-charge fields. Its `usd` is the estimated charge reserved immediately before a potentially billable attempt, not a fabricated invoice. `actual_usd` is UNKNOWN. Approval bounds the planned estimate, not vendor pricing changes, taxes or account billing. Failed/ambiguous submissions may still cost money.

The same output directory resumes saved jobs and completed files. A `.pending` marker without a job ID stops automatic retry. Inspect the provider dashboard and reconcile billing before manually clearing it. `.sae.lock` prevents concurrent writers; after a crash, verify the worker stopped before clearing a stale lock. Do not delete unresolved paid-job folders. Execution fingerprints lock the plan, models, rates and renderer font; key rotation itself does not invalidate a plan.

## Assemble, QA and export

For manual providers, save outputs in `outputs/media/<variant_id>/clip-00.mp4` through `clip-05.mp4` and `voice.mp3`, matching the template's shot count. `script.json` defines the spoken copy. The fal backend uses the same filenames in its output directory.

```bash
sae assemble --plan outputs/demo-plan/variants.json --media outputs/media \
  --aspect 9:16 --out outputs/assembled

sae qa outputs/assembled/VARIANT_ID.mp4 --preset meta_9x16 --whisper --out outputs/qa

sae export outputs/assembled/VARIANT_ID.mp4 --preset amazon_sb_16x9 \
  --plan outputs/demo-plan/variants.json --media outputs/media --out outputs/amazon/VARIANT_ID.mp4

sae qa outputs/amazon/VARIANT_ID.mp4 --preset amazon_sb_16x9 --whisper --out outputs/amazon-qa
```

Replace `VARIANT_ID` with an ID from the plan. `assemble --variant ID` selects one. Aspect changes on branded masters require `--plan` and `--media` so captions, disclaimer and packaging are **recomposed**, not cropped away. Generic source videos without assembly provenance are center-cropped with a manual-review warning.

Assembly normalizes/concatenates clips, overlays the real PNG and logo, burns timed script captions, adds persistent AI disclosure and the kit's disclaimer, creates a brand end card, and measures/normalizes narration to -14 LUFS with a -1 dBTP ceiling. Overlong narration is rejected rather than silently cut. Models do not guarantee consistent actor identity across shots. Only the first supplied packshot is used by the initial compositor; all kit assets remain locked.

Install transcription only if needed: `python3 -m pip install -e '.[transcription]'`. `assemble --whisper` can use local word timestamps for captions. `qa --whisper` independently transcribes the final video. The first Whisper run may download a model. Without Whisper, `qa --transcript independent.json` accepts a **genuine observed transcript** with `text`, `source: "human_transcript"`, and `media_sha256` for the exact video. Do not submit the intended script as an observed transcript.

| Preset | Dimensions | Encoding |
| --- | --- | --- |
| `meta_9x16` | 1080×1920 | H.264 MP4, 24 fps, AAC |
| `meta_4x5` | 1080×1350 | H.264 MP4, 24 fps, AAC |
| `tiktok_9x16` | 1080×1920 | H.264 MP4, 24 fps, AAC |
| `amazon_sb_16x9` | 1920×1080 | H.264 Main, 24 fps; 6–45 s; warns above 20 s; ≤500 MB |
| `amazon_sb_9x16` | 1080×1920 | Same Sponsored Brands rules |
| `amazon_listing` | 1920×1080 | H.264 MP4, 24 fps, AAC |

Audio exports use AAC 44.1 kHz at 128 kbps, above the requested 96 kbps minimum. QA checks first/last decoded frames and samples three positions for letterboxing. It writes `qa_scores.csv`, JSON reports and a contact sheet PNG per video. Caption/transcript match must be ≥95%; absent transcript is UNKNOWN and fails. Loudness tolerance is ±1 LUFS around -14; measured true peak must be ≤-1 dBTP. Packaging duration is verified from a matching compositor/video hash, **not computer-vision detection**; inspect visibility/occlusion manually. No automatic check grants delivery approval.

## Compliance boundaries

The original `scripts/supplement_compliance_gate.py` and `skills/ugc-video-factory` remain intact; v2 reuses their banned-claim rules and adds `audit_variant_v2`. v2 treats the full FDA disclaimer as required whenever a benefit claim appears. This is a conservative engine rule; [FDA structure/function guidance](https://www.fda.gov/food/food-labeling-nutrition/structurefunction-claims) discusses labeling requirements and substantiation. Inclusion in a kit is not evidence that a claim is true.

AI actors may not claim a customer experience or personal result. An AI label does not legitimize a fake review; see [16 CFR 465.2](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-D/part-465/section-465.2). Regex checks cannot catch every implied, euphemistic or visual claim. Review the actual footage, ingredient accuracy, disclosures, licensed assets and [current Amazon creative/specification rules](https://advertising.amazon.com/resources/ad-specs/sponsored-brands-video) before uploading. The presets implement the requested constraints; they are not platform certification or legal clearance.

## Tests, demo and current limits

```bash
python3 -m unittest discover -s tests -v
# Optional development-only Pillow extra to regenerate the drawn fictional PNGs:
python3 -m pip install -e '.[demo-assets]'
python3 scripts/draw_demo_brand.py
```

The demo brand, packaging, claims and presenters are fictional. No sales, lift, conversions, testimonials or winning-performance numbers are claimed. Local synthetic-media smoke tests validate composition and export mechanics; a sine wave is a test signal, not a spoken demo. Such a fixture correctly fails caption/transcript QA when no observed speech transcript is present.

Remaining: live paid-provider verification; semantic/visual claim analysis; stronger actor identity consistency; broader reference-ingest automation; richer motion/caption design. Human approval before delivery is required. Real campaign results: **UNKNOWN**.

## License and services

MIT; see [LICENSE](LICENSE). Preserve the attribution to `karimzzy68-dotcom/ugc-video-factory` for the existing foundation. New `sae/` code is original; no code from `hypit-ai/hypit` is incorporated. Provider models/media/font licenses have their own terms.

Need it done for you? [Sapphire Lead](https://sapphirelead.com).
