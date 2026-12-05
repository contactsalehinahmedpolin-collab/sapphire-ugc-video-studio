# Existing UGC workflow

The original Sapphire UGC Video Studio workflow remains in `skills/ugc-video-factory/`, `templates/`, and `install_macos.sh`. It was built on the MIT Sapphire Lead co-founder pipeline (`karimzzy68-dotcom/ugc-video-factory`), with macOS adaptation and a pre-spend supplement claim/pacing gate.

```bash
./install_macos.sh
python3 scripts/supplement_compliance_gate.py --duration 8 --script "Morning routine felt flat until I dialed in daily habits that help support steady focus all afternoon."
```

The new executable engine is independent of agent skill installation. Legacy gates remain for compatibility; the engine adds an exact approved-copy boundary and mandatory human review reports.
