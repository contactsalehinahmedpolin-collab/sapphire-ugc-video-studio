# House workflow: how the work is done

Collected 2026-11-26 from real production work. Follow it unless the user says otherwise. Brand facts, characters and outfits belong in the project's `CLAUDE.md`, not here.

## Order of work (never skip a gate)
1. **Research**: watch every reference video (frame sheets, transcript) and read the product website. Say what you saw.
2. **Intake**: ask the questions in `intake.md`.
3. **Script**: write it and show it. Generate nothing until the script is approved. A pasted script is used word for word.
4. **Cost plan**: images, clips, seconds, model, credits, plus a redo allowance. Wait for a clear yes. A complaint, "redo" or "do it now" is not a yes to a new paid batch. If asked which route is cheaper or simpler (start frames or reference-to-video), price both and recommend one.
5. **Character sheet** (if the character or outfit is new): see `character-sheets.md`. Get approval.
6. **One test first**: one start frame, then one clip, reviewed, before the rest. Go script by script, scene by scene.
7. **Show all start frames** as image files, in scene order, and get approval before video.
8. **Clips**: first show a prompt table (clip, start frame, action, line) with the quoted cost and get a yes. Then check each clip (frames, speech, lip sync) before showing.
9. **Hand-off**: one folder with only the final files, the full path, per-clip transcript and edit instructions. Put B-roll there too, and say which version is newest when a file was replaced.

## Fixed choices
- Images: Seedream 5.5. Video: Kling 3.0 at 720p (motion transfer: `kling3_0_motion_control`). Never switch silently.
- No text, captions, logos-as-text, stickers or music in generation prompts. All of it goes in the edit.
- Only AI characters the user confirms they own are used as faces or bodies; log the confirmation in the project file. Adults, clothed, moderate necklines, nothing explicit.

## Redo rules
- Change only what the user asked to change. Everything else stays identical (face, body, outfit, room, light, framing).
- Approved items are locked. Redo only the failing frame or scene.
- Match the reference exactly when asked ("1:1"): camera height and distance, pose, room, light, outfit.
- Do not change an outfit unasked. One outfit and one room per script; different between scripts and between brands.
- Keep every take. A frame or take the user picks, even an earlier rejected one, is used as it is: name its flaws, do not swap in your own.
- Pass finished job ids straight into the next step and use the batch tools for several scenes.
- "More videos with this character" can mean a whole new video: new script table, frames and clips, a different set and outfit, nothing reused unless asked.
- After two failed redos of the same thing, say what is not working and ask.

## Scripts
- Main format (beat table: Beat | Time | Spoken): **hook, problem, promise, mechanism, objection, proof, offer, risk reversal**. In short videos group two beats per segment; mark unspoken beats "-".
- Short format: **hook, meat, CTA** only (about 3 s, 5 s, 3 s). One meat, not several.
- Segments are 3 to 5 s (3 s is Kling's minimum). About 2.0 to 2.7 words per second. Stay under the length given.
- Hooks must differ clearly from each other, one hook idea per video (question, result, "if you are...", search bar, POV note, text message). The overlay part is added in the edit.
- Call out the target viewer and the problem, sell the outcome, then the offer and a plain CTA.
- It must sound like a person talking, not an ad. The story must fit the setting of the video.
- Facts come from the product site: list "facts used", "not used" and anything to confirm (conflicting guarantees, prices). Invent no reviews or numbers.
- For ad platforms, avoid explicit words; show the idea visually.

## Scenes that look real
- Every clip has its own action, emotion and camera angle; never a row of identical talking heads. The speaker really speaks in the shot.
- UGC default: the creator talks to the camera while doing something, in a bright ordinary home. Overhead hands-only shots and voice-over only when asked.
- The product appears only in scenes that talk about it and is never created mid-shot: it is already in the start frame, or enters in a hand from off-screen. Add an end frame only when the final pose matters.
- State real product size. Check label, hands, fingers and count at full size.
- Plan around what video models get wrong (pouring, pumping, objects appearing, fast handling): set the start frame so the action is already under way.
- Light and camera distance match the reference. Normal, natural light unless a mood is requested.
- Story or couple scenes: a wide shot showing the whole room, phone-shot and not cinematic, with movement and a reaction. A close static two-shot was rejected.
- Before-and-after versions of a story reuse the same start frame, camera position and seats.
- Shots with the phone resting on a counter: wide, slightly low and off-level, subject off-centre.

## Edit preferences
- Captions: clean UGC font, white with black outline, no italics unless asked, slightly small to medium, lower on the frame, inside the safe zone, never over the face or product.
- Finish the last word; remove awkward pauses; cut walking and dead air.
- Music fits the mood and sits under the voice (check with `earshot`); add sound effects sparingly.
- Edit every video in the batch, not only the first.
- An effect the user says they will add (for example a blur) is left to them; deliver clean clips.

## Reporting
Say what was spent, what failed and what was not checked. Give status during long waits. Put the full path of the final file in the delivery message without waiting to be asked.
