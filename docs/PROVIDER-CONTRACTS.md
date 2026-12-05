# Provider adapter references

Implementation uses public API contracts, not another product's code.

- [Gemini video understanding](https://ai.google.dev/gemini-api/docs/video-understanding): compressed inline MP4 analysis. This adapter uses the v1beta generateContent REST endpoint, JSON output and local template validation. Model availability varies by account; set GEMINI_MODEL in .env.
- [fal LTX 2.3 text-to-video schema](https://fal.ai/models/fal-ai/ltx-2.3/text-to-video/api): 6/8/10-second output, 9:16/16:9, 24fps, generated audio disabled. Queue submission IDs are persisted before polling; no automatic resubmission after an ambiguous request.
- [ElevenLabs speech conversion](https://elevenlabs.io/docs/api-reference/text-to-speech/convert): selected licensed voice ID, eleven_multilingual_v2, MP3 output. Responses and API error bodies are not logged.

These contracts were inspected during implementation. Local tests mock all external calls. They do not establish live account permissions, model availability, latency, output quality, vendor billing or platform acceptance.
