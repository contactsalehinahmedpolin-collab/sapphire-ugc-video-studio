## Strategy & SPEED Header (Constraint-First)
1. **Today's Constraint + Data Proof:** Current funnel metrics UNKNOWN. The dashboard last verified 2026-12-02 reports 0 booked calls (`06 Context/systems/FUNNEL_CONSTRAINT_DASHBOARD.md` in the owner's vault). This is a client-delivery engineering bet; no revenue effect has been measured.
2. **Named Bet:** We believe a reusable local pipeline reduces the work needed to review ad variants, betting on a compliance-gated CLI/UI MVP, expecting a runnable 10-variant demo by 2026-12-06; leading indicator: rendered files with reports and passing tests.
3. **Speed & Execution Plan:**
   - **ETA (hours):** Initial estimate 2–4 hours; elapsed development time is not tracked here.
   - **Done in next 4 hours:** Completed local engine, tests, demos and PR preparation.
   - **Blocker:** Live paid-provider verification needs keys, reviewed product assets and explicit spend approval.
   - **Decision type:** Reversible implementation; feature branch and PR explicitly requested. No paid calls or publishing.
4. **Output:** `sapphire_video/`, `scripts/demo_engine.py`, `tests/test_engine.py`, `docs/ci/test.yml`, `README.md`; local artifacts under ignored `outputs/`. These are review artifacts; nothing is published to ad platforms.
5. **Outcome Report:** No metric moved yet — learned the local 20-variant path renders successfully. 45 local tests pass; 10-variant demo and a separate 20-variant batch completed; full-size Meta and Amazon smoke outputs each measured 11 seconds. Rework: yes — fixed unknown-rate estimates, offscreen mobile feedback and interrupted-write handling during verification.
6. **One Recommendation:** Review the local demo, then authorize one small paid integration smoke run with a real approved product.
   - *Rejected path 1:* Implement every future preset now — would delay validation of the core path.
   - *Rejected path 2:* Claim platform compliance or paid-provider success from mocks — unsupported by evidence.

Done: local CLI/UI, strict templates, safe copy matrix, text gate, exact packaging overlays, disclosures, cost estimates/attempt ledger, resume protections, MIT license retained, documentation, tests, inactive CI definition. GitHub rejected active workflow upload because the current OAuth credential lacks workflow scope; SSH authentication is unavailable.

Not done: live provider verification; automated visual QA scoring; remaining presets; winning-format library; guaranteed actor consistency; cloning reference typography/transitions; browser uploads and reference analysis controls; vendor invoice reconciliation.

Polin must click: inspect the demo and review the PR. Paid verification requires a separate spend decision; no keys were read for a paid call during development.

Mentor Board (public principles paraphrased): Blakely — DO show a concrete reviewable sample. Bezos — DO keep implementation reversible and paid calls explicit. Jobs — DO keep one worksheet and two presets. Hormozi — DO prove batch production before making outcome claims.
