# Style library

Pick the style, then use its prompt words, model, camera and edit rules. Evidence level is marked: [P] studied on Pinterest in this project (images viewed), [W] from video studied, [K] general knowledge, not yet verified on Pinterest. Upgrade [K] to [P] when refs are studied. Never name a real studio's character, a show or an actor in any prompt. Never use celebrity faces (many Pinterest "Pixar" posts use real celebrity reference photos: do not copy that).

## 1. Real-life UGC [W] (see formats.md A)
Phone front camera, eye level, ordinary tidy room, window light 5500K, real pores and sheen, mid-sentence mouth, hands busy, handheld sway, angle change every 2-4 s, macro on label, one outfit per script. Models: NB2 / Seedream 5.5 / Soul 2.0 for frames; Kling 3.0 for talk shots. Edit: captions, zoom cuts, text hook in the edit.

## 2. 90s romcom / film [P: reels, doc]
35mm grain, halation on lights, warm tungsten lamps against cool blue night, glamorous cast, luxe set. Shots: wide, over-the-shoulder, insert, extreme close-up, reaction. Models: Seedream 5.5, Soul Cinema, Cinema Studio Image; Kling 3.0 per shot. Edit: laugh track, sting, end card.

## 3. Pixar-style 3D animation [P: 25 refs viewed]
Visual DNA seen across the refs: stylised proportions (larger head, big glossy eyes with clear catchlights), smooth skin with soft subsurface glow, simplified pores, chunky readable hair strands, soft knit and fabric detail, warm saturated palette, soft rim light, shallow depth of field, clean seamless backdrop (a bright yellow gradient was the most common), or a warm lived-in room with bokeh. Poses: three-quarter, gentle head tilt, thinking hand at chin, peeking from behind a door. Character sheets: front, side, back plus expressions on white.
Prompt skeleton: "Stylized 3D animated portrait of [age, look], large expressive glossy eyes with catchlights, smooth soft subsurface skin, detailed [hair], [outfit with fabric texture], polished CGI rendering, cinematic animated-feature character design, warm soft key light with rim light, shallow depth of field, [background]. Vertical 9:16." Do not say "Pixar" plus a real person's likeness. Models: Nano Banana 2/Pro, Seedream, FLUX; video Kling 3.0 or Wan: ask for "smooth 24 fps CGI animation, subtle blink, eye darts, head tilt". Ad logic: a cute character demonstrating the product with exaggerated reactions; keep speech short.

## 4. Claymation / stop motion [P: 25 refs viewed]
Visual DNA: hand-sculpted plasticine with visible thumbprints and seams, matte surface, slightly lumpy proportions, exaggerated big smiles and teeth, googly oval eyes, knitted woollen clothes with chunky texture, miniature sets (felt, cardboard, painted backdrops), tilt-shift shallow focus, warm studio light, visible fingerprint wrinkles. Backdrops are flat bright colours or tiny diorama rooms. Prompt skeleton: "Hand-sculpted clay stop-motion character of [subject], visible thumbprints and clay texture, matte plasticine, exaggerated expressive face, chunky knitted [clothes], miniature handmade set, soft studio light, shallow depth of field." Video: "stop-motion 12 fps jerky feel, slight clay wobble, no smooth CGI motion", 3 s clips. Models: GPT Image 2.x / Nano Banana Pro for texture; Kling 3.0 / Wan for motion.

## 5. Anime / Ghibli illustration [K]
Painted backgrounds, soft watercolour skies, flat cel shading, thin line art, wind in hair and grass. Models: Recraft V4.1, Seedream; video Wan 2.6/3.0, Kling 3.0. Verify on Pinterest before relying.

## 6. VHS / 2000s camcorder / Y2K [K]
Date-stamp-free (no text in prompts; add stamp in the edit), 4:3 crop, soft focus, blown highlights, tape noise, handheld wobble, flash photography look. Models: NB2/Seedream; video Kling 3.0 with "camcorder footage" wording, degrade in the edit with ffmpeg noise/blur.

## 7. Luxury product commercial [K]
Slow dolly, glossy black or marble surfaces, rim lights, droplets, macro on texture, shallow DOF, low-key lighting. Models: Seedream 5.5 / Cinema Studio Image; video Veo 3.1, Cinema Studio Video 3.0, Kling 3.0 Pro. Voice-over via TTS; text in edit.

## 8. Product macro / ASMR [W partly: serum dropper videos]
Extreme close-up of the product and hands: dropper, tearing a packet, pouring, texture smear; clean background; hand in foreground. Models: Seedream / NB2 for frame; video Kling 3.0 std or Veo 3.1 Lite. Sound: SFX only, no speech.

## Mix rules
- One style per ad. A hybrid (e.g. UGC hook then Pixar demo) is allowed only as separate clips joined in the edit.
- Safety: stylised characters are fictional; do not present them as real customers.
- Claims follow the rules the user records in their project CLAUDE.md. Keep health and income claims within what the advertiser can substantiate and the ad platform allows.

## Field lessons (Reddit r/AI_UGC_Marketing posts, May 2026; single-author claims, treat as directional)
- Prompt in 5 layers: (1) specific, un-airbrushed character ("curly highlighted hair, subtle under-eye texture, small gold hoop"), not "beautiful woman"; (2) environment as storytelling ("white subway-tile bathroom, glass shower door, dark towel on the left, window light from the right"); (3) explicit product interaction and hands ("holding a white glass jar"); then camera and speech.
- Models make the product about 3x too big unless exact dimensions are written in the prompt (matches our own lesson).
- Lip sync holds only if each spoken beat is under about 12 words.
- With Seedance 2.0, text-to-video with 2 reference photos kept identity better than image-to-video (one tester). Test on a single clip before adopting.
- Common stylised-video prompt shares exist for clay (Wan 3.0 clay stop-motion, Seedance 2.0 miniature clay, Runway Gen-4.5 claymation) and Pixar-style (Kling): search "[style] [model] prompt" on Reddit. Reddit pages often block automated reads, so search snippets may be all you get.

## Pinterest boards found for unstudied styles (titles only; pin pages are login-walled)
- Anime/Ghibli: "Ghibli Video Aesthetic" idea board, Ghibli-style adverts (Lawson).
- VHS/Y2K: "Camcorder Aesthetic Video", "Vhs Camcorder Aesthetic", "Early 2000s Camcorder", "Y2k Videos Aesthetic".
- Luxury: "Perfume Commercial Video", "AI Video Spec Ads by CPHfilms", "Cinematic AI Image Prompts & Ideas" (promptplum).
- 90s film: "Film Photography Aesthetic", "How to Take 90s Photos", Kodak Portra 400 looks.
URLs are in the research notes of the 2026-11-20 session; open them signed in to study images.

## Research status (be honest)
Studied with images viewed: Pixar (25), claymation (25), Pinterest UGC video (8+8 thumbnails, 12 full frames of one), the 4 film reels. NOT yet studied: anime, VHS/Y2K, luxury, macro, 90s film on Pinterest. Logged out, Pinterest returns about 25 results per search; use several query variants per style to reach 100 (4 queries x 25), or sign in to the browser pane for more.
