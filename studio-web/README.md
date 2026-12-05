# Sapphire Studio browser app

A private browser UI for the Sapphire Supplement Ad Engine. It supports brand kits, five format presets, reviewed variant planning, server-side compliance checks, local MP4 rendering, six output geometries, private project/video storage, cost controls, and a disabled-by-default fal adapter.

## Current deployment

https://sapphire-ad-engine-demo-review.editor-sapphirelead.chatgpt.site

Owner-private. Sign in with the owning ChatGPT account. No paid provider calls were made to develop/test this version; `ALLOW_PAID_GENERATION=false` is configured in production.

## Run locally

Node 22+:

```bash
npm ci
# In a fresh clone, create local hosting configuration from the example.
cp .openai/hosting.example.json .openai/hosting.json
npm run build
npx wrangler dev --port 8897
```

Local Wrangler config uses a local R2 bucket and a development identity. Neither is deployed by the Sites hosting manifest. Never set DEV_MODE in production.

## Validate

```bash
npm test
npm run build
```

The automated tests exercise actual seed compliance, 200-variant planning, claim rejection, unknown rates, identity boundaries, user isolation, budget checks, immutable job snapshots, and the paid-disable guard. Manual browser checks verified actual MP4 generation/download, 1920×1080 H.264 Main at 24 fps, cloud export persistence, rejected medical copy, mobile overflow and provider-disabled UI.

## Render modes

- **Local product video:** packaging/captions/disclosures are composed in the browser, encoded into H.264 MP4 using FFmpeg WebAssembly, inspected via decoded frames, and saved to private storage. No AI inference charges. Narration is optional and must be supplied by the user. Browser FFmpeg first use downloads about 31 MB, then caches it. Keep the tab open; batch rendering is serial and can take time.
- **AI source generation:** server-side fal REST adapters persist receipts and a cost-attempt ledger. Disabled unless a server FAL_KEY exists and ALLOW_PAID_GENERATION is explicitly enabled. Each batch still needs approved rates and an explicit cost confirmation. Live provider billing/quality integration has not been tested. Never enter keys into browser fields.

Local product videos are not AI actor footage. A passing text gate is not legal/platform clearance. Human review and independent transcript comparison remain required for delivery. Missing audio/transcription evidence is reported as unknown, never fabricated as a pass.

## Storage and privacy

The Sites access policy is owner-private. APIs require the platform user identity and same-origin writes. R2 records are scoped by user; provider keys are server environment secrets only. Project backups include supplied brand images, claims and copy, so keep them private. The UI never transmits packaging into a generative model; packaging is composited from the actual PNG.

## License

Original studio code: MIT. Existing CLI attribution remains in the parent repository. FFmpeg wrapper is MIT; the separately loaded FFmpeg core is GPL-2.0-or-later, with source/build and license notices linked in the About dialog and `/licenses.txt`. JSZip is MIT. No hypit-ai/hypit code is incorporated. No world-first, superiority or advertising-performance claim is made.
