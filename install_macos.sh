#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILL_SRC="$REPO_DIR/skills/ugc-video-factory"
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills"
ln -sfn "$SKILL_SRC" "$HOME/.agents/skills/sapphire-ugc-video-studio"
ln -sfn "$SKILL_SRC" "$HOME/.claude/skills/sapphire-ugc-video-studio"
ln -sfn "$SKILL_SRC" "$HOME/.codex/skills/sapphire-ugc-video-studio"
echo "[✓] Installed sapphire-ugc-video-studio into Claude Code, Codex & Agent Skills."

for skill_root in "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  ln -sfn "$REPO_DIR/skills/supp-ad-engine" "$skill_root/supp-ad-engine"
done
echo "[✓] Installed supp-ad-engine alongside the existing studio skill."
