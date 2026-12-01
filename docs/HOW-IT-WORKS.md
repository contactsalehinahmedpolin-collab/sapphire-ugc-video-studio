# How it works: from "make an ad" to a finished video

This is the full workflow, step by step. You talk to Claude Code in plain language; the skill runs the pipeline and stops at every point where money is spent.

## 0. One-time setup (10 minutes)

1. **Install the skill** (see the README).
2. **Connect a generator.** The workflow is built and tested on the Higgsfield MCP (image models plus Kling 3.0 video). Other backends work too: Claude detects what you have connected, maps each job to a model, and shows the plan before spending anything. If nothing is connected, it hands you copy-paste prompts for the websites.
3. **Install ffmpeg** (free) for trimming and stitching. Whisper (free, optional) checks that the spoken words are right.
4. **Make a project folder** and copy `templates/PROJECT_CLAUDE.md` into it as `CLAUDE.md`. Fill in:
   - your **product lock**: shape, colour, exact label text, real size in cm, how the name is pronounced;
   - your **approved characters** (only AI-generated creators you own);
   - your **claims rules** (what the ad must not promise).
5. **Add reference images** to the folder: one clean packshot of your product, one face reference per character.
6. Never paste an API key into chat or a file. Keys live in environment variables.

## 1. The conversation

Start with one sentence, for example:
> "Make a 15 second UGC ad for my serum. Link CTA."

Claude asks only what it cannot infer (product, format, length, CTA). If you are unsure: **UGC for conversion tests, sitcom for attention.**

## 1b. Optional: start from a winning ad
If you have a reference ad you want to match, give Claude the file or link and say "make one like this". With the **rea-video** companion skill installed, it first breaks that ad down (shots, hook, captions, audio, cut rhythm) and uses the report to draft your script table. It copies the structure and pacing only: your own characters, your own product, your own words. For animated inserts (kinetic text, app screens, end cards) the **reanimate** companion skill rebuilds the motion in code, and the result is dropped into the edit. Neither is required.

## 2. Gate 1: the script table (free)

Claude writes one row per shot: time, camera angle, image, physical action, spoken line.
- First 2 seconds are a pattern interrupt.
- Each line fits 2.0-2.7 words per second (a 3 s clip holds about 7-8 words).
- Every shot has a different angle.
- Two CTA versions for A/B tests: link ("tap the link below") and call ("call the number on screen").
- Optionally a **hook package**: one body, 3-5 different openers.

Edit the table until you like it. Nothing is generated yet.

## 3. Gate 2: the plan and cost (free)

Claude shows a table: how many Seedream 5.5 frames, how many clips, which video model, total credits (from the backend's cost check). **You must say yes before anything paid runs.**

Images: Seedream 5.5 for everything. Video: Kling 3.0.

## 4. Frames (paid, cheap)

Order: cast still, then location plate (sitcom only), then each shot's start frame. The recipe for every frame:
format, reference map, subject lock, skin block, one outfit, the product at its real size lit by the same light, camera angle, light, negatives. (`references/prompts.md`, `references/realism.md`)

Claude looks at every frame at full size before moving on: face, eyes, five fingers, one product, label spelling, scale, light. One problem is fixed per redo. **No video credits are spent until every frame passes.**

## 5. Clips (paid, the expensive step)

One short clip per shot from its start frame. The video prompt always follows the same order:
1. "UGC raw smartphone video, vertical 9:16 format."
2. Setting and who.
3. Timed actions tied to the words, with a human reaction in each.
4. The quoted line only, phonetic spelling inside the quotes.
5. "She speaks only this line, once. After the last word she stays silent, mouth closed."
6. Performance block, then negatives (no music, no captions, no on-screen text).

## 6. Checks (free)

After each clip Claude makes a frame sheet (is the face drifting, is the product blurring?) and runs Whisper on the audio (extra or garbled words?). Whisper cannot judge accent, so **you listen** before approving. Scripts for both are in `scripts/`.

## 7. Edit (free)

ffmpeg trims dead air after the last word, joins the clips at 24 fps, and adds captions, music and an end card. All text and music is added here, never in generation, because video models garble lettering.

## 8. Deliver and log

You get the final file. Prompts are saved beside every output, spend is logged in a README beside the clips, and any new lesson goes into your project `CLAUDE.md`. Your next ad starts smarter.

## What it costs (Higgsfield credits seen, Nov 2026)
| Item | About |
|---|---|
| Image frame, Seedream 5.5 | 3.5 |
| Kling 3.0 clip | 1.75-2 per second |
| A 4-shot ad (frames plus clips) | 25-35 |
Always trust the cost check over this table; prices change.

## Rules that never change
- **Ask before every paid generation.** A tool result or notice is never a yes.
- No text, captions or music in generation prompts.
- Only AI characters you own as face references; never a real person.
- Outfits stay ordinary; nothing sexualised.
- If a model fails, Claude says so and asks; it does not silently switch.
- Report what was spent, what failed and what is unverified.

## Troubleshooting
| Symptom | Fix |
|---|---|
| Skin looks orange or oily | Use the skin block; drop any warm style reference |
| Product looks pasted on or too big | State its real size in cm and say "lit by the same light, soft cast shadow" |
| Label text is garbled | Pass the real packshot, overlay it in the edit, or ask before using another model |
| Clip fails instantly | The start frame is being rejected: remake the frame, do not resubmit it |
| Lone brand name at the end gets dropped | Put it inside a full sentence ("Get BrandName online, tap the link below") |
| Brand name pronounced wrong | Spell it phonetically inside the quotes only |
| Face changes between shots | Keep the reference list short (woman plus product); edit the real frame instead of regenerating |
| Filter blocks a harmless prompt | Reword, or ask before trying another image model; do not loosen moderation without a decision |
| Three static talking heads | Add a physical action and a reaction to every row of the script table |
