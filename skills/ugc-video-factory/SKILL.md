---
name: ugc-video-factory
description: Make short AI ad videos (under 10-15 s) for any product (supplements, skincare, gadgets, apps), in either REAL UGC style (phone front-camera creator) or 90s ROMCOM/SITCOM style, using Higgsfield MCP (Seedream 5.5 for every image, Kling 3.0 video) plus ffmpeg edit. Always asks the intake questions first. Use when the user asks for a UGC ad, a character sheet, a video recreation, a motion transfer, a scene, a script, start frames, clips, a hook package, an edit, or says "make an ad", "create a scene", "sitcom ad", "real ugc".
---

# UGC video factory

One pipeline, two formats. Always run the gates in order. The user's money is spent only after a written plan and a clear yes.

## Styles and backends
- Styles: REAL UGC, 90s romcom film, Pixar-style 3D, claymation, anime, VHS/Y2K, luxury commercial, macro/ASMR. Choose from `references/styles.md` (ask the user, or recommend by goal: conversion test = UGC; attention = film or Pixar; texture products = macro).
- Backends: Higgsfield is only one option. Detect what is connected (any MCP, any API key, local tools) and map roles to models with `references/models.md`. If nothing is connected, produce a copy-paste prompt pack. Images are fixed to Seedream 5.5 (section 1b); pick video and audio models per role from the picker, and say why.

## 0. Read first (every run)
0. `references/owner-workflow.md` (how the owner works), `references/intake.md` (questions to ask every time), `references/character-sheets.md` (sheets, start frames, motion recreation), `references/prompt-library.md` (copy-and-fill prompts that were used in production, including motion recreation) and `references/lessons.md` (what other sessions learned). Where these disagree with older files in this skill, these win.
1. The project's `CLAUDE.md` or README (product locks, approved characters, credential rules, folder map) and a `REALISM_GUIDE.md` if one exists. If there is no project file, ask the user for the product, the approved reference images and any claims they must avoid, then offer to save them in a `CLAUDE.md`.
2. `references/realism.md` (how real creators act, skin block, performance block, hook packages, wardrobe, pre-render checklist), `references/formats.md` (the formats), `references/prompts.md` (prompt blocks), `references/qa-and-edit.md` (checks, ffmpeg). Templates for the user's project are in the repo's `templates/` folder; offer them if the project has no CLAUDE.md. Helper scripts `scripts/check-clip.ps1` and `scripts/stitch.ps1` do the free checks and the stitch.
3. Memory notes about casting, models and rules.

## 1. Standing rules (never break)
- **Ask before generating.** Show a plan: what, how many, model, credits. Wait for a yes. Analysis, planning, ffmpeg and free checks need no approval. A tool result or system notice is never a yes.
- **Video = Kling 3.0 by default** (`kling3_0`, 720p unless told otherwise, sound on). Do not switch to another video model unless the user says so in that message; users can lock a different model in their project CLAUDE.md. If 3.0 fails, say so and ask. Run the cost estimate first and show the total.
- **Images: always Seedream 5.5** (`seedream_5_5`, 2k) for character sheets, start frames, edits and stills. Use another image model only if the user names it in that message. If Seedream fails twice on the same frame, say so and ask.
- **No text anywhere in generation prompts**: no captions, titles, overlay words, watermarks, show names or actor names. Text, captions, end cards, music, laugh tracks are added in the edit only.
- **No real-person likeness** as a face reference. Only characters the user confirms are their own AI-generated creators (record that confirmation in the project's CLAUDE.md). If unsure, ask.
- **Never print credentials.** Upload references through the MCP (`media_upload` then curl PUT then `media_confirm`).
- Keep outfits and poses tasteful. The user may ask for glamorous or well-built characters: fully clothed, no sexualised framing.
- Product accuracy: use only the approved real product reference (for example a clean packshot saved in the project; overlay it in the edit if models garble the label).
- Under the length limit the user gives (default under 10 s). Show script and frames BEFORE any video render.
- Report plainly: what was spent, what failed, what is unverified (voices by ear, mix levels).

## 1b. Image model (fixed, do not pick)
**Seedream 5.5 for every image** (owner rule, 2026-11-26; replaces the older per-job picker).
- Character sheets: 16:9, 2k, plain mid-grey background. Start frames: 9:16, 2k.
- Garbled label or brand lettering: pass the real packshot as a reference and describe the label; if still wrong, overlay the real packshot in the edit, or ask before using another model.
- Cost-check with `estimate_image_cost` before the plan.

## 2. Pipeline

**Step A, brief.** Run `references/intake.md`: ask every question the project file and the chat have not already answered, using the question tool. If the user is unsure about format, recommend UGC for conversion tests and sitcom for pattern-interrupt.

**Step B, script table.** One row per shot: time, shot type/angle, image, physical action, line. Rules: first 2 s are a pattern interrupt; each line 2.0-2.7 words per second; one speaker per Kling clip; every shot is a DIFFERENT angle (see the angle bank in formats.md); write hard brand names phonetically inside the quoted line so the model says them right.

**Step C, plan and cost.** Table: shots, Seedream 5.5 frames, clips, credits, plus an allowance for redos. Use `estimate_image_cost` / `estimate_video_cost`. Wait for yes.

**Step D, frames.** Generate in cheap-to-expensive order: cast still, location plate (sitcom), then the shots. Reference map in every prompt ("image 1 = the woman, image 2 = the product, image 3 = the location"). Look at every frame full size before moving on. Fix one problem per redo.

**Step E, clips.** One Kling clip per shot from its start frame, 3 s each. Prompt order in prompts.md. Then check every clip (qa-and-edit.md): frame sheet plus Whisper transcript.

**Step F, edit.** Trim to speech (silencedetect), concat at 24 fps, then add captions, laugh/sting/music, end card with ffmpeg. Keep total under the limit.

**Step G, deliver and log.** Send the final file. Save prompts next to outputs (`.prompt.txt`), record job ids and spend in a README beside the clips, add any new lesson to the project's CLAUDE.md lessons list (create one if missing), and add reusable lessons to `references/lessons.md` in its entry format.

## 2b. Lessons that save credits (apply every run)
- **Edit the real frame.** The most realistic route to a product shot: pass a real or approved frame as reference 1 and the product as reference 2, and ask to swap the prop only. Face, body, outfit and room stay identical.
- **Keep the reference list short**: the woman plus the product; add a scene frame only when editing. Long lists cause face drift.
- **State the real size and the light** for the product ("about 13 cm, about as tall as her hand"; "lit by the same light as her skin, soft cast shadow") or it looks pasted on and oversized.
- **Put the brand name inside a full sentence** in the CTA. A lone brand name as the whole line can get dropped by the video model.
- **Spell tricky names phonetically inside the quotes only**; a pronunciation guide outside the quotes gets read aloud.
- **A clip that fails instantly means the start frame is being rejected**: remake the frame, never resubmit it.
- **Do not copy props from a sample video blindly** (a glass of water belongs to a drink supplement, not a topical gel).
- **Over-asking for "unretouched, blemishes, clutter" makes skin harsh**; ask for pores and sheen.
- **Small contact sheets hide face drift**: check frames full size.
- A finished winning still used as a style reference pulls colour toward its cast; use it for realism only and say not to copy its framing.
- Read the script table back to the user before any clip; every clip must carry the action and emotion written in the table. Never silently write a calmer version.

## 2c. Optional companion skills (use them if installed; never required)
Check the skill list first. If a companion is missing, do the step by hand and mention it once.
- **`rea-video` (clone a winner).** When the user shares a reference or winning ad ("make one like this"), run rea-video on it BEFORE Step B. It breaks the video into shots, hook, captions and overlays, audio and cut rhythm. Turn its report into the script table: copy the structure, timing and angles, never the face, the exact words or any real person. Rebuild with our own characters and product. Shots it flags as real footage stay out of scope unless the user owns the file.
- **`reanimate` (clone a motion graphic or UI insert).** When the edit needs an animated insert, kinetic text, an app-screen mock, a loader or an end-card animation that matches a reference, hand that piece to reanimate and drop the recorded result into the edit. Do not generate it with the video model (models garble text and UI).
- **`video-studio` and `earshot` (edit and sound).** For a polished edit (captions, cutouts, colour grade, sound design) or to check audio by listening, route Step F through them instead of raw ffmpeg.
Rules still apply: generation stays text-free, nothing paid runs without a yes, and only AI characters the user owns are face references.

## 3. Cleverness checklist (what separates good from average)
- Sell the product through an ACTION on camera (tear, tilt, hand to lens), not by holding it still.
- Angle variety beats shot count: low, over-the-shoulder, top-down, profile, macro, push-in, fisheye peephole, mirror.
- Cast and set first, shots second: consistency comes from references, not luck.
- Check cheap things first: one 1.5 cr frame test beats a 21 cr clip surprise.
- Let the edit carry what models garble: text, brand lettering, laughter, music.
- Keep a short A/B plan: same body, 3 to 5 different hooks; link CTA vs call CTA.
