#!/usr/bin/env python3
"""
macOS / Apple Silicon Multi-Agent Video-Edit Skill Adapter
Ports Claude Code video-editing skills cleanly across Claude Code, OpenAI Codex,
and Google Antigravity on macOS (arm64 / zsh / Homebrew FFmpeg).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TARGETS = {
    "claude": Path.home() / ".claude" / "skills" / "video-edit",
    "codex": Path.home() / ".codex" / "skills" / "video-edit",
    "agents": Path.home() / ".agents" / "skills" / "video-edit",
}


def check_macos_toolchain() -> dict:
    tools = {}
    for bin_name in ["ffmpeg", "ffprobe", "python3", "node"]:
        path = shutil.which(bin_name)
        tools[bin_name] = path or "MISSING"
    arch = os.uname().machine if hasattr(os, "uname") else "unknown"
    return {"arch": arch, "tools": tools, "ready": all(v != "MISSING" for v in tools.values())}


def rewrite_for_macos_agent(text: str, agent: str) -> str:
    # Normalize Windows path separators and PowerShell idioms to POSIX zsh
    text = text.replace("~/.claude/skills", f"~/.{agent}/skills") if agent in {"codex", "agents"} else text
    text = re.sub(r"winget install\s+\S+", "brew install ffmpeg", text, flags=re.I)
    text = text.replace("powershell", "zsh").replace("PowerShell", "zsh")
    return text


def verify_render_with_ffprobe(video_path: Path) -> dict:
    if not video_path.exists():
        return {"ok": False, "error": f"File not found: {video_path}"}
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"ok": False, "error": "ffprobe not installed (run: brew install ffmpeg)"}
    res = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,nb_frames", "-of", "json", str(video_path)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return {"ok": False, "error": res.stderr.strip()}
    return {"ok": True, "ffprobe": res.stdout.strip()}


def port_skill(source_dir: Path, targets: list[str], dry_run: bool = False) -> list[str]:
    actions = []
    if not source_dir.exists():
        raise FileNotFoundError(f"Source skill directory not found: {source_dir}")
    for agent in targets:
        dest = TARGETS[agent]
        actions.append(f"port {source_dir} -> {dest} (agent={agent}, dry_run={dry_run})")
        if dry_run:
            continue
        dest.mkdir(parents=True, exist_ok=True)
        for p in source_dir.rglob("*"):
            if ".git" in p.parts or p.is_dir():
                continue
            rel = p.relative_to(source_dir)
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            if p.suffix.lower() in {".md", ".txt", ".sh", ".py"}:
                content = p.read_text(encoding="utf-8", errors="ignore")
                out.write_text(rewrite_for_macos_agent(content, agent), encoding="utf-8")
            else:
                shutil.copy2(p, out)
    return actions


def main():
    p = argparse.ArgumentParser(description="macOS / Apple Silicon multi-agent video-edit skill adapter.")
    p.add_argument("--doctor", action="store_true", help="Check macOS ffmpeg/ffprobe/python3/node toolchain")
    p.add_argument("--source", type=Path, help="Path to upstream video-edit skill directory")
    p.add_argument("--targets", nargs="+", default=["codex", "agents"], choices=list(TARGETS.keys()))
    p.add_argument("--verify", type=Path, help="Verify rendered output video using ffprobe")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    if args.doctor:
        import json
        info = check_macos_toolchain()
        print(json.dumps(info, indent=2))
        sys.exit(0 if info["ready"] else 1)

    if args.verify:
        import json
        res = verify_render_with_ffprobe(args.verify)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["ok"] else 1)

    if args.source:
        for line in port_skill(args.source, args.targets, dry_run=args.dry_run):
            print("[✓]", line)
        return

    p.print_help()


if __name__ == "__main__":
    main()
