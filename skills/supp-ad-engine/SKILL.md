---
name: supp-ad-engine
description: Drive the Sapphire Supplement Ad Engine CLI to plan, gate, estimate, render, assemble, QA and export human-reviewed supplement ad batches, especially for Amazon brands. Use inside a checkout containing sae/ and formats/.
---

# Supplement ad engine

Work in the repository root. Use `sae --help` for the current CLI; do not invent options. No web UI, database or additional agents are needed.

1. **Intake:** get the owned/licensed winning format, destination, exact logo/PNG packshots, licensed font, factual product details, approved claims, required disclaimer and explicit AI actor declarations. Never infer claim approval from an Amazon listing or a competitor ad. The bundled Demo Greens assets are fictional fixtures, not evidence for a real product.
2. **Plan:** choose/edit a `formats/*.yaml` format; retain source timing as shot data. Configs use YAML 1.2's JSON subset so stdlib can parse them. Run `sae plan --format … --kit … --n … --out …` (1–200; use 30–200 for production). Read per-variant reports. If dedupe leaves too few combinations, expand reviewed hooks/CTAs/actors rather than duplicating lines.
3. **Gate:** `sae gate --plan …`. Fix rejected copy and re-plan in a fresh directory. Only exact approved claims or explicitly human-reviewed paraphrase mappings are accepted. Never weaken the gate to get a render through. Disclosing AI does not make a fabricated testimonial acceptable.
4. **Estimate:** `sae estimate --plan … --pricing pricing.yaml`. UNKNOWN rates are not zero. Show the operator the backend, task counts, billable seconds and total; rates come from their editable pricing file.
5. **Approval:** wait for the human's explicit yes before paid generation. Put that approved amount in `sae render --backend fal --approve-cost …`. Prior authorization for a specific batch/amount remains valid. Prompt-pack and Higgsfield instruction modes make no API calls; their USD 0 covers writing files only, not manual generation.
6. **Render:** prefer `--backend prompt-pack` to review prompts/references first. FAL_KEY comes from process environment only; never ask for it in chat, put it in a kit, print it or commit it. Manual/Higgsfield outputs must use the named `clip-00.mp4`… and `voice.mp3` paths. Packaging references are overlay-only, never generation inputs. Stop on ambiguous submissions; inspect the ledger, saved jobs and vendor dashboard before retrying. Do not delete pending markers just to resume.
7. **Assemble:** `sae assemble --plan … --media … --aspect … --out …`, optionally `--whisper`. Verify that source footage contains no generated labels, extra products or outcome assertions. Assembly burns script captions, AI disclosure and disclaimer, overlays real packaging and makes a brand end card.
8. **QA and export:** `sae qa … --preset … --whisper`, inspect contact sheets and reports, fix failures, then `sae export … --preset … --out …`. Re-run QA on final exports. For an aspect change supply `--plan` and `--media` so the engine recomposes safe areas. Caption match without an independent transcript is UNKNOWN and fails QA; never use the script as if it were an observed transcript.
9. **Human delivery decision:** present final QA, compliance reports and cost ledger. Human approval is mandatory before delivery/upload. A passing automated check is not legal clearance or platform acceptance. Do not publish or send files unless the user separately authorized that action.

Preserve `skills/ugc-video-factory`, the legacy claim gate and their MIT attribution. No code from hypit-ai/hypit may be incorporated.
