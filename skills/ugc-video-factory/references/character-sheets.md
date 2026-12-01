# Character sheets, start frames and motion recreation (Seedream 5.5)

All images: `seedream_5_5`, 2k. Plan, cost and a yes first.

## 1. Prepare references (free)
1. From the source video or photo, extract with ffmpeg: a face close-up frame and a full-figure frame.
2. Confirm the person is an AI model the user owns; log it in the project `CLAUDE.md`. If not confirmed, copy only pose, outfit and setting in words and use an owned character's face.
3. Give sharp references: crop the face panel and the front-body panel at full resolution. A downscaled whole sheet loses the face and dress. To take only an outfit, crop below the neck.

## 2. Character sheet
Settings: 16:9, 2k. Pass the references as `image_references`.

Layout: plain flat mid-grey seamless studio background, even soft neutral light; four full-body views in a row (front, three-quarter, side profile, back) at one scale and floor line; two large head-and-shoulders close-ups (front, three-quarter). Empty hands, no props, no text.

Prompt blocks, in this order:
1. "Photorealistic character reference sheet of the adult AI creator shown in the reference images. Recreate exactly this person, same identity in every view."
2. **Face**: shape, skin tone and finish, eyes and eyeliner, brows, nose, lips, makeup.
3. **Hair**: length, colour, texture, parting.
4. **Figure**: described as it appears in the approved reference, in plain words. Do not replace it with generic wording, and do not exaggerate beyond the reference. A new outfit gets a new sheet.
5. **Outfit, identical in every view**: garment, fabric, neckline (moderate), sleeves, length, shoes, jewellery, nails.
6. **Layout** (above).
7. "Real photograph with natural fine skin texture. No text, no labels, no captions, no watermark, no props."

Show it full size. Check face against the reference first, then figure, outfit, hands.

To fix a sheet that came out on a white background, pass that sheet as the only reference and ask for the same layout on plain mid-grey (one pass worked, 2026-11-26).

## 3. Start frame ("main frame")
Settings: 9:16, 2k. Best results come from **editing a real or approved frame**.

Reference order: image 1 = the scene frame, image 2 = the character sheet (or face crop plus body crop), image 3 = the product or outfit.
With no scene frame, this order also worked: image 1 = the approved sheet, image 2 = a sharp original face photo, image 3 = the product.

Prompt shape:
1. "Edit the first reference image." Name what must stay: room, framing, perspective, light, colours, exact pose, props.
2. "The woman/man is the AI creator from the second reference image: same face, hair, figure, accessories."
3. The one change, described fully (outfit, product swap, room or face).
4. Product: copied from its reference, real size in cm, label readable, same light, soft contact shadow, exactly one.
5. "Ordinary iPhone video frame, natural skin, mild softness. No text, no captions, no watermark."

Rules:
- **One change per edit**, in this order if several are needed: outfit and product, then room, then face. Each pass says "keep everything else exactly identical".
- For a face change: "change only the face", describe it, add "match face skin tone to the body and the room light".
- Match the reference's **first frame**: crop distance (close-up or full body), pose, hand position, what covers the face.
- Light and skin finish must match the source clip. Too clean or too dim looks fake.
- Sheer or lace fabric can turn see-through, especially in motion: ask for a fully opaque lining and check.
- From scratch (no scene frame), use the UGC prompt blocks in `prompts.md`, with the sheet as reference 1.
- Two characters: one sheet each, then pass both sheets into the scene frame.
- Odd hands: run a hands-only edit and keep everything else identical.

## 4. Recreate a video's motion
1. Make the start frame matching frame 1 of the driving video. Get approval.
2. Upload frame and video: `media_upload`, PUT the file, `media_confirm`.
3. `motion_control` (model `kling3_0_motion_control`), resolution 720p, `scene_control: "image"` to keep the start frame's room. Quote the cost, get a yes.
4. Wait, download, then compare frame sheets with the source. Check face, hands, fabric.
5. A rejected job (for example "nsfw") is reported to the user. Do not resubmit without being told; never loosen moderation on your own. A more covered outfit is the usual fix.

## 5. Save
Keep every output with its `.prompt.txt`, job id and reference list: sheets in `reference/characters/`, frames and clips in the project's assets folder. A finished job id can be passed as a `medias` value in a later edit or clip, with no re-upload.
