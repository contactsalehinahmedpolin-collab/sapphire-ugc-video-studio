# Model picker (backend-agnostic)

The skill works with ANY backend. Think in ROLES first, then map each role to whatever the user has connected.

## Step 1: detect the backend (free, do this first)
Look at the tools available this session and at env/config the user mentions:
- Higgsfield MCP (`generate_image`, `generate_video`, `models_explore`): use `models_explore recommend` and `estimate_*_cost`.
- Other MCPs: fal, Replicate, Runway, Luma, Pika, Krea, Freepik, Google (Gemini/Imagen/Veo), OpenAI (gpt-image), Kling or MiniMax or ByteDance APIs, ElevenLabs, Midjourney bridges.
- Raw API keys (env var names only; never print values): call the vendor REST API with a small script, upload references first, poll for the result.
- Local: ComfyUI/Automatic1111 if running.
- Nothing connected: switch to PROMPT-PACK mode. Produce the script table, every image prompt and every video prompt as copy-paste text with the reference list, and tell the user which website tool fits each (below). Ask them to paste results back for checking.
Never assume a model exists: query the backend's model list and cost endpoint, show the plan, wait for a yes.

## Step 2: roles
| Role | Needs | Why it matters |
|---|---|---|
| R1 Cast still | identity from refs, skin realism | face consistency for the whole ad |
| R2 Scene edit | up to 5-10 reference images, instruction edits | keeps room, outfit, product while changing pose |
| R3 Product-accurate shot | real label legible | brand lettering is where models fail |
| R4 Text/typography frame | clean text (only if the user wants a designed ad frame) | never for UGC |
| R5 Start-frame to video with speech | lip sync, native audio, 3-15 s | the talking shot |
| R6 Motion/camera shot without speech | physics, camera moves | inserts, macros, B-roll |
| R7 Video edit / continuation | restyle, extend | fixes and variants |
| R8 SFX, music, voice | text-to-audio | laugh track, sting, voiceover |

## Step 3: recommendations (verified on the Higgsfield MCP, plus web research Nov 2026; web sources are vendor blogs, treat as directional and re-test)
### Images
**Fixed rule: Seedream 5.5 for every image** (SKILL.md 1b). The table below applies only when the user names another model, or a backend has no Seedream (say so and ask).
| Need | First choice | Alternatives | Notes |
|---|---|---|---|
| Real UGC cast and scenes (R1, R2) | Seedream 5.5 (3.5 cr, very natural skin; tested) | Nano Banana 2 (1.5 cr, holds identity), Soul 2.0 (made for UGC/fashion), Nano Banana Pro (best consistency, slower) | Realism recipe + skin block |
| Cinematic / 90s film stills | Seedream 5.5 (tested: good film shots), Soul Cinema, Cinema Studio Image 2.5 | Nano Banana Pro | add grain, halation, lens in words |
| Product-accurate packaging (R3) | GPT Image 2 / 2.5 / 2.6 or OpenAI Hazel (best text), Nano Banana Pro | Grok Image 2.0 (sharp labels in edits), Ideogram 4.5 | or overlay the real packshot in the edit |
| Pixar / 3D animated | Nano Banana 2 / Pro (the Pinterest Pixar prompts were made with it), Seedream | FLUX.2/3, Kling Image 4.0 | style words below; never name a studio's characters |
| Claymation / stop motion | GPT Image 2.x or Nano Banana Pro (texture and fingerprints) | Seedream, FLUX | "hand-sculpted clay, thumbprints, matte plasticine" |
| Anime / Ghibli / illustration | Recraft V4.1, Seedream, Midjourney Niji if available | Wan 2.x for video | |
| Typography posters, logos, end cards | Ideogram 4.5, GPT Image, Recraft | - | or draw text in the edit |
| Consistent multi-reference scenes | Nano Banana 2.1 / Pro, FLUX 3 Image (10 refs), MiniMax H3 Image (16 refs), Grok Image 2.0 (10 refs) | - | |
| Cheap drafts / angle tests | Nano Banana 2 Lite, Z Image, Seedream 5.0 Flash | - | test a prompt here before the 3.5 cr model |
| Angles of one frame | 3D Jutsu Angles (Seedream Pro) | the 12-angle grid prompt | |
### Video
| Need | First choice | Alternatives | Notes |
|---|---|---|---|
| Talking UGC shot, speech + lip sync (R5) | Kling 3.0 (default; 3 s clips, one speaker) | Veo 3.1 (best audio/dialogue in tests), Seedance 2.x, Higgsfield Intone (talking head), Sync Lipsync 3 (fix lips after) | default; use another only if the user says so |
| Cinematic camera moves / sitcom | Kling 3.0, Veo 3.1, Cinema Studio Video 3.0/4.0 | Seedance 2.5 (multi-ref, longer, costly) | one clip per shot, trim in the edit |
| Product macro / B-roll (R6) | Kling 3.0 std, Veo 3.1 Lite, Seedance 2.5 Flash | Hailuo (physics, fast iterations) | no speech needed |
| Stylised (Pixar, clay, anime) | Kling 3.0, Wan 2.6/3.0 (stylised, open weights), Seedance | Hailuo | ask for "stop-motion 12 fps feel" for clay |
| Cheap tests | Kling 3.0 Turbo, Hailuo, Grok Video 1.5 Lite, Veo 3.1 Lite | - | |
| Whole scene in one go | Seedance 2.5 / Kling 4.0 (multi-shot) | - | more expensive and harder to control; per-shot clips give better control |
| Restyle / extend / replace object | Kling 3.0 Omni Edit, Genjutsu, FLUX 3 Video Edit | Ad Multiplier Recreate (recreate a source ad for a new product) | |
| Upscale / frame rate | Topaz, Bytedance upscale, FPS Boost | - | |
### Audio
SFX (laugh, whoosh): Mirelo text-to-audio (cheap). Music/sting: ElevenLabs Music. Voice: ElevenLabs or the model's native speech. Dubbing/lipsync: Sync Lipsync 3, dubbing.

## If the user has no Higgsfield: mapping
- Nano Banana 2/Pro = Gemini image models. GPT Image = OpenAI Images API. Seedream = ByteDance (Volcengine/BytePlus, also fal/Replicate). FLUX = Black Forest Labs (fal/Replicate). Ideogram/Recraft = their own APIs.
- Kling = Kling API, or fal/Replicate. Veo = Gemini API / Vertex. Seedance = BytePlus. Hailuo = MiniMax. Wan = Alibaba or open weights. Runway and Luma = their APIs.
- Same prompt blocks work everywhere; only the reference-upload step and parameter names change. Look up the parameter names in the vendor docs instead of guessing.
- Prompt-pack mode websites: Gemini app (Nano Banana), ChatGPT (GPT Image), Kling, Runway, Luma, Hailuo, Pika, Midjourney.

## Pricing reality (Higgsfield credits seen)
NB2 1.5 | Seedream 5.5 3.5 | Kling 3.0 std 1.75/s, pro 2/s | Kling 4.0 720p 2.25/s | Seedance 2.5 720p 7/s | SFX 0.75 | music 0.44. Always re-quote with the cost tool.
