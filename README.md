# Sapphire UGC Video Studio (macOS & Multi-Agent Edition)

Personalized **Sapphire Lead Founder Edition** of the AI UGC & sitcom product ad pipeline — upgraded for **macOS / Apple Silicon**, **Claude Code + Codex + Antigravity**, and **supplement / DTC ad compliance**.

## What Makes This Edition Different

- **Pre-Spend Supplement Compliance & Pacing Gate (`scripts/supplement_compliance_gate.py`)**: Automatically blocks Meta/TikTok rejection triggers (`cure`, `treat`, `heal`, `miracle`, `guaranteed`, `FDA approved`) and enforces compliant *"helps support"* structure-function copy + 2.0–2.7 words/sec pacing **before** spending a single video credit.
- **Native macOS / Multi-Agent Installer (`./install_macos.sh`)**: Replaces Windows PowerShell setup with one-command symlinking into `~/.claude/skills`, `~/.codex/skills`, and `~/.agents/skills`.
- **Full Shot-by-Shot Ad Pipeline**: Brief → Script Table → Cost Approval Gate → Start Frames → Video Clips → Whisper + Frame Sheet QC → FFmpeg Assembly.

## Quickstart

```bash
git clone https://github.com/contactsalehinahmedpolin-collab/sapphire-ugc-video-studio.git
cd sapphire-ugc-video-studio
./install_macos.sh

# Validate a DTC supplement hook before spending credits
python3 scripts/supplement_compliance_gate.py --duration 8   --script "Morning routine felt flat until I dialed in daily habits that help support steady focus all afternoon."

# Run unit tests
python3 -m unittest tests/test_compliance_gate.py
```

## Attribution & License

MIT License © 2026 Salehin Ahmed Polin. Built on the MIT Sapphire Lead co-founder pipeline (`karimzzy68-dotcom/ugc-video-factory`) with macOS multi-agent tooling and deterministic supplement compliance gates.
