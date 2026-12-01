# [Brand] UGC video project

Copy this file into your project folder as `CLAUDE.md` and fill in the brackets. The ugc-video-factory skill reads it first on every run.

**Rule: always ask before generating.** Show the plan (what, how many, which model, cost) and wait for a yes before any paid image or video job.

## 1. Product lock
| Field | Your value |
|---|---|
| Product name and how to say it | [e.g. Brandname (pronounced brand-name)] |
| Shape and colour | [e.g. white pump bottle, clear overcap] |
| Label text exactly as printed | [copy it letter for letter] |
| Real size | [e.g. 13 cm tall, about as tall as her hand] |
| Approved reference image | `reference/product-packshot.png` |
| One-line positioning | [what the product is for] |

## 2. Claims rules
- Allowed: [what the ad may say]
- Never say: [what it must not promise]

## 3. Characters (AI-generated creators you own)
| Script | Character | Face reference | Outfit | Room |
|---|---|---|---|---|
| A | [name] | `reference/characters/a.png` | [one outfit] | [one room] |
| B | [name] | `reference/characters/b.png` | [different outfit] | [different room] |
Record here, in your own words, that each character is an AI-generated model you own. Never use a real person's face as a reference.

## 4. Models
- Images: Seedream 5.5 for everything (sheets, start frames, edits).
- Video: Kling 3.0, [720p or 1080p], sound on. [Change here if you lock another model.]
- Backend: [Higgsfield MCP, or other]

## 5. Format defaults
- Length: [e.g. hook 3 s + body 5 s + CTA 3 s]
- CTA: [link / call / both for A/B]
- Style: [REAL UGC / sitcom / other]

## 6. Credentials
Keys live in environment variables only. Never print them, log them or write them to a file.

## 7. Folder map
| Path | What |
|---|---|
| `reference/` | packshot and characters |
| `scripts/` | script tables |
| `frames/` | start and end frames |
| `clips/` | generated clips plus `.prompt.txt` |
| `final/` | stitched videos |

## 8. Lessons log
Add one line each time something new is learned (what broke, what fixed it).
1. [lesson]
