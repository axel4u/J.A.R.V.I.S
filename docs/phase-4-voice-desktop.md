# Phase 4 — Voice and Windows desktop

## First increment
Manual read-latest-reply and stop-speech controls in the web command center. Uses browser speech synthesis with a voice reporting localService and English language. No remote fallback, no automatic playback. Reads at most 4000 characters. Speech state drives the neural orb; this is not audio amplitude visualization.

## Manual acceptance tests
1. Start the backend and frontend using frontend/README.md.
2. Obtain an English assistant reply, then select Read latest reply.
3. Confirm audible playback and speaking orb state.
4. Stop speech; confirm playback stops.
5. Navigate away during playback; confirm cancellation.
6. Submit another message during playback; confirm cancellation.
7. On a browser without a local English voice, confirm an explanatory error and no remote fallback.

CI must pass TypeScript, backend and integration checks. Physical audio tests require a Windows device with supported browser voices.

## Remaining milestones
- Explicit push-to-talk and local speech recognition with bounded recording, no background capture.
- English, Hindi and Bengali recognition and synthesis evaluation.
- Wake-word detection, opt-in, visible listening status and immediate disable.
- Audio-level visualization and cancellation lifecycle.
- Tauri Windows shell, tray and controlled startup.
- Allowlisted desktop actions, explicit approval and audit trail; no arbitrary shell.
- Windows packaging, privacy review, hardware tests and release documentation.

No microphone access, wake-word service, native desktop executable or Windows automation is implemented in this increment.
