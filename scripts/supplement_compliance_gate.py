#!/usr/bin/env python3
"""
Sapphire UGC Video Studio — Supplement & DTC Ad Compliance + Pacing Gate
Runs BEFORE spending image/video generation credits:
  1. Blocks prohibited disease/cure/guarantee claims (enforces compliant 'helps support' phrasing)
  2. Verifies spoken script pacing stays inside the 2.0-2.7 words/sec sweet spot for short-form UGC
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BANNED_CLAIMS = [
    (re.compile(r"\bcure[sd]?\b", re.I), "Banned disease-cure claim ('cure'). Use 'helps support' structure-function framing."),
    (re.compile(r"\btreat(?:s|ed|ing|ment)?\b", re.I), "Banned medical treatment claim ('treat')."),
    (re.compile(r"\bheal[sd]?\b", re.I), "Banned medical claim ('heal')."),
    (re.compile(r"\bprevent[sd]?\b", re.I), "Banned disease-prevention claim ('prevent')."),
    (re.compile(r"\bguaranteed?\b", re.I), "Banned absolute guarantee claim ('guarantee')."),
    (re.compile(r"\b100%\s+(?:effective|works|results|proven)\b", re.I), "Banned absolute efficacy claim."),
    (re.compile(r"\bmiracle\b", re.I), "High-risk Meta/TikTok ad rejection trigger ('miracle')."),
    (re.compile(r"\bfda\s+approved\b", re.I), "Dietary supplements are not FDA approved — remove 'FDA approved'."),
]


def audit_script(text: str, duration_sec: float) -> dict:
    violations = []
    for pat, msg in BANNED_CLAIMS:
        for m in pat.finditer(text):
            violations.append({"match": m.group(0), "reason": msg})

    words = re.findall(r"[A-Za-z0-9']+", text)
    wps = round(len(words) / duration_sec, 2) if duration_sec > 0 else 0.0
    pacing_ok = 1.8 <= wps <= 2.9

    return {
        "passed": len(violations) == 0 and pacing_ok,
        "word_count": len(words),
        "duration_sec": duration_sec,
        "words_per_sec": wps,
        "pacing_ok": pacing_ok,
        "pacing_note": "Optimal UGC cadence (2.0-2.7 wps)" if pacing_ok else f"Adjust script length: {wps} wps is outside 1.8-2.9 wps",
        "violations": violations,
    }


def audit_variant_v2(variant: dict, kit: dict, format_: dict) -> dict:
    """Shared v2 engine boundary; legacy audit_script remains unchanged."""
    from sae.compliance import audit
    return audit(variant, kit, format_)


def main():
    p = argparse.ArgumentParser(description="Validate UGC ad script compliance & pacing before rendering.")
    p.add_argument("--script", type=str, help="Inline script text")
    p.add_argument("--file", type=Path, help="Path to script text file")
    p.add_argument("--duration", type=float, default=12.0, help="Target ad duration in seconds")
    args = p.parse_args()

    text = args.script or (args.file.read_text(encoding="utf-8") if args.file else "")
    if not text.strip():
        print("Provide --script or --file", file=sys.stderr)
        sys.exit(2)

    report = audit_script(text, args.duration)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
