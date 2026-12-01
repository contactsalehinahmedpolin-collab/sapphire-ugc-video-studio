# Checks and edit (free steps, no approval needed)

## Before spending video credits (frames)
Look at every frame full size: face, eyes, hands (five fingers), product count and spelling, scale (real size), light direction on the product, same woman and outfit across the set, room matches the plate.

## After each clip
- Frame sheet: `ffmpeg -i clip.mp4 -vf "fps=3,scale=240:-1,tile=6x1" sheet.jpg` then look for face-size drift, glance away, blur on the product, a blade-thin or warped product mid-motion.
- Audio: `ffmpeg -i clip.mp4 -vn -ar 16000 -ac 1 clip.wav`, then Whisper `small` (see the Tools lesson in lessons.md; `medium` crashes). Compare with the intended line. Whisper cannot judge accent: the user listens.
- Speech timing: `ffmpeg -i clip.wav -af silencedetect=n=-35dB:d=0.25 -f null -` to find where speech ends; trim about 0.5 s after the last word.

## Edit
- Trim and concat: re-encode every piece `-r 24 -c:v libx264 -crf 17 -c:a aac`, then concat. Keep total under the user's length limit.
- Caption: `drawtext` with Arial Bold, safe zone away from the bottom UI, only in the final seconds.
- End card: 1 s navy card with brand and CTA, made with a drawtext on a `color` source.
- Sitcom extras: laugh burst right after each punchline (never over the next line), sting at the end card, mixed with `amix`/`adelay` at modest level.
- Verify the final: frame sheet, Whisper on the final audio (lines intact), duration.

## Deliver and log
Send the final with the file tool. Beside the clips write a README with job ids, prompts, transcripts, trims and credits spent. State what is unverified.
