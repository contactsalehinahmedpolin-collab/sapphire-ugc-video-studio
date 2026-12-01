# Prompt library: prompts used in real production

Taken from four production chats (motion recreation x2, product videos x2), 2026-11-26. Brands and characters are replaced with [placeholders]. Copy a block, fill it, keep the structure. Images: Seedream 5.5, 2k. Video: Kling 3.0, 720p, sound on. Some of the originals were rendered with an earlier image model or in `pro` mode; the fixed choices above apply now. Plan, cost and a yes first.

Placeholders: [PRODUCT] = shape, colour, exact label lines, size in cm. [HAND] = the hand description (skin tone, nails, one ring) so hands match across shots.

## A. Motion recreation ("do this video with our model")
Order that worked:
1. Pull frames from the driving video: face crops and a full-figure frame. For a sheet, put them on one reference board (face and hair crops on one side, figure and outfit on the other).
2. Confirm the person is an AI model the user owns.
3. Character sheet (B). Approve.
4. Start frame matching frame 1 of the driving video: same crop distance, pose, hand position, what covers the face, light.
5. Change one thing per pass, in order: outfit and product (C1), room (C2), face (C3). Approve each.
6. Only then run `kling3_0_motion_control`, 720p, `scene_control: "image"`. Do not start motion while the frame is still changing: a run was stopped because the face needed to change first.

What gets rejected: wrong framing (full body where the clip opens close up), a downscaled whole sheet as the only reference (wrong dress and figure), sheer fabric turning see-through in motion, and a content-filter "nsfw" status (report it; use a more covered outfit).

Close-framing start frame:
> Vertical 9:16 frame from a real creator-style UGC video, handheld front-camera close framing. Reference image 1 shows the exact outfit and figure; reference image 2 shows the exact face and hair. The exact same woman and the exact same outfit as the references. [face, hair]. Framed from the top of her head to her mid thighs, camera close, head about 12 percent from the top, face large and centred. [exact pose from frame 1, e.g. both arms extended toward the camera, open palms up, five natural fingers each]. Mouth slightly open mid-sentence, eyes on the lens. Outfit exactly as reference 1: [fabric, neckline, sleeves, length, fully opaque lining]. [room and light as in the video]. Ordinary iPhone video frame, mild natural softness. No text, captions, watermark, extra people.

Recreate the clip's own first frame: ask for "the same room, lighting, extremely close selfie framing, pose, expression, outfit and jewellery", then name "the only change". Describe light in numbers if needed (warm indoor about 3800K) and name the room's fixed parts (wall, door, handle, ceiling).

## B. Character sheets
Four views plus close-ups (default):
> Photorealistic character reference sheet of the adult AI creator shown in the reference board (age [n]). Recreate exactly this woman, same identity in every view. Face: [shape, skin, eyes, liner, brows, nose, lips, makeup]. Hair: [length, colour, texture, parting]. Figure, matching the references: [plain description]. Outfit, identical in every view: [garment, fabric, neckline (moderate), sleeves, length, jewellery, nails, feet]. Layout: one wide landscape sheet, plain flat mid-grey seamless studio background, soft even light. Left two thirds: four full-body standing views, head to toe, same scale and floor line: front, three-quarter, strict side profile, back. Right third: two large head-and-shoulders close-ups stacked: front into the camera, and three-quarter with a soft smile. Empty hands. Real photograph with natural fine skin texture. No text, labels, captions, watermark, mirror or props.

Three-panel wardrobe fitting (good for outfit fidelity):
> The attached reference images are the single source of truth for this woman's face, hair, skin tone and outfit. Create a horizontal three-panel photographic character appearance sheet on a plain mid-grey studio backdrop with thin white vertical separators, soft even front light in all panels: a wardrobe fitting, live-action realism, natural skin with visible pores, subtle grain. [woman, hair, makeup, outfit with materials]. Left panel: front of the outfit from neck to footwear, head above the crop. Centre panel: full-length rear view. Right panel: one large head-and-shoulders portrait with clear space above the head. Exactly one visible face across the sheet. Outfit and colours identical across views.

Story sheets: one sheet per character, with three face close-ups in the expressions the script needs (neutral, soft smile, angry frown).

## C. Frame edits (one change each; "keep everything else exactly identical")
C1 outfit and product:
> Edit the first reference image. It is the scene: [describe]. Keep the same room, framing, perspective, props, colours, light and her exact pose. The woman is the AI creator from the second reference image. Change her outfit only: replace [old] with [new]. Replace [object] on the counter with the single [PRODUCT] from the third reference image, standing exactly where it was, label facing the camera and readable, real size [cm], lit by the same room light with a soft contact shadow and faint reflection. Exactly one bottle, five natural fingers per hand, no [old object], no extra text, no watermark.

C2 room:
> Edit the first reference image. Keep the woman completely unchanged: face, hair, figure, outfit, accessories, pose, size and position. Replace the whole [room] with a clearly different one: [walls, fixtures, counter, 5 to 8 named objects, light and colour temperature]. None of the old [list the old objects] remain. [keep the product line].

C3 face:
> Edit the first reference image. Change only the woman's face to the face of the AI creator in the second reference image: [features]. Make her hair match: [hair]. Her face must be clearly recognisable as that woman. Keep everything else exactly identical: body, pose, hands, outfit, room, product, framing, light. Match face skin tone to the body and room light.

C4 lighting only: "Edit reference image 1 changing ONLY the lighting. Keep the same camera, framing, room, people, poses, expressions, clothes. New lighting: [lamp on or off, window, colour, mood]."
C5 hands only: "Changing ONLY the woman's hands... [where each hand rests], five slim natural fingers clearly separated, no extra or fused fingers."
C6 remove gear: "Remove the tripod and phone from the foreground completely." Better: never mention them when generating.
C7 next moment: "Edit reference image 1 into the next moment of the same video. Keep the camera position, framing, room and light exactly identical. Same two people (identical faces) and clothes. Now [new positions and expressions]."

## D. Start frames from scratch
Talking UGC (sheet = reference 1, packshot = last reference):
> Vertical 9:16 frame from a real creator-style UGC phone front-camera video. The exact same woman as the first reference image (character sheet): [identity], identical outfit: [outfit]. She sits on [seat] in an ordinary tidy bright [room], daylight from a window on the left. Straight-on eye-level selfie framing from the hips up, face large, she leans slightly toward the lens as if she just pressed record, mid-sentence, eyebrows raised, eyes on the lens. In her right hand beside her face she holds the single [PRODUCT] from the last reference image, label facing camera, five natural fingers. Soft neutral daylight, ordinary iPhone video frame, not retouched. No text, captions, watermark, extra bottles or fingers.

Reaction variants that read as different shots: eye-roll with a palm-up exasperated hand; close sideways smirk with one eyebrow raised; relaxed with the product demonstrated in an open palm; friendly half-smile pointing down (CTA).

Hands only (unboxing, demo):
> Vertical 9:16 top-down flat-lay frame from a real creator-style UGC video, camera locked directly overhead, shot on an ordinary iPhone. A light linen bedspread in a bright ordinary bedroom. [centre object]. Hands only, no face, entering from the bottom edge: [HAND], [exact action with the [PRODUCT]]. Exactly one of each object, five natural fingers per hand, no text, no watermark.

Wide story scene (phone propped):
> Vertical 9:16 frame from a real UGC iPhone video, phone propped on a dresser across the room, candid wide shot, mild phone softness. An ordinary lived-in [room] in normal light: [8 named details]. [character 1 doing something relaxed, not yet reacting]. [character 2 entering or starting the action]. Both fully inside the frame with space around them. Neutral skin, no text, no watermark, no extra people.

Counter phone shot: "phone propped on the bathroom counter, slightly tilted (small canted angle), low and a little off to one side, subject off-centre", with counter objects in the foreground.

## E. Kling 3.0 clip prompts
Talking selfie:
> UGC raw smartphone video, vertical 9:16 format. [who and where], talking to her phone camera. 0-1 s she [pattern-interrupt movement]. 1-4 s she talks with natural head and shoulder movement, glancing at the bottle once and back at the lens. She says exactly: "[line]" She speaks only this line, once, in a natural warm female voice. After the last word she stays silent, mouth closed. Bottle stays steady with label facing camera. No extra words, no music, no captions, no on-screen text.

Two lines in one clip: time each ("0-3.5 s ... says exactly: A. 3.5-4.5 s pause, one blink. 4.5-8 s says exactly: B.").

Product action on exact words:
> 0-6 s: only talks to the camera with the bottle held still; nothing in the palm. 6-8 s: as the words "[phrase]" are said, press the pump once and a small bead lands in the open palm, then hold still. Never rubs or spreads; no second pump, no spray in the air.

Dispensing: "the bottle stays upright directly above the open palm, nozzle pointing down at it; one press; a drop lands in the centre of the palm; then both hands still." (A fully clean result is unverified: check the clip.)

ASMR hands-only:
> Locked-off top-down camera, hands only, no face. [timed actions]. Audio: close-mic ASMR foley only, crisp: [name each sound: cardboard rustle, thud on linen, fingertip taps, cap click, pump hiss]. No speech, no voice, no music, no captions.
Product sounds can come out near silent: check loudness and be ready to add them in the edit.

Soft whisper voice: "lowers her voice to a soft whisper... Audio: close-mic whisper, soft breaths, faint fabric rustle, quiet room tone. A woman's voice only." State the voice gender, or it can drift.

Two-person dialogue (wide):
> phone propped across the [room], wide shot, tiny natural phone shake, [light]. [starting positions]. 0-3 s, nobody speaks: [entrance]. 3-5.5 s: A, still, says clearly, "[line]". B's mouth stays closed. 5.5-8 s: B says clearly, "[line]". A's mouth stays closed. 8-9 s: [exit action]. Each person speaks only their one line, once; nobody speaks while moving. No music, captions, extra people or camera zoom.

## F. Voice-over (only when asked)
Cut the creator's speech from her rendered clips and pass it to `seed_audio` as `audio_references`; spell the brand phonetically. A sample under 10 s was too short to clone a voice. On-camera speech is the default.

## G. Status of these prompts
Approved by the user: the first motion start frame, a bright-room product explainer with voice-over, the casual-outfit start frames for the second product video. Used but with open flaws or no final verdict: the second motion recreation, the pump-fix shot, the two-person dialogue clips (seat-hop and lip sync).
