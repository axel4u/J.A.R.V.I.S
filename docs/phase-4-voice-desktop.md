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

## Phase 4.2 — Local transcription

From backend with the virtual environment active, install `pip install -e ".[voice,dev]"`. Obtain a trusted multilingual Faster-Whisper CTranslate2 model separately (not an English-only model). In PowerShell set:

```powershell
$env:JARVIS_VOICE_ENABLED = "1"
$env:JARVIS_WHISPER_MODEL_DIR = "C:\\models\\whisper-small"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

POST raw mono PCM16 16kHz WAV to /api/v1/voice/transcribe?language=auto with Content-Type: audio/wav. Languages: auto, english, hindi, bengali. Maximum 30 seconds and 964096 bytes; upload timeout 15 seconds. One inference per process. No automatic model downloads or cloud fallback. Audio is not written to disk by this code; OS memory paging is not controlled. Inference itself has no hard timeout and cancellation cannot interrupt native inference. Keep loopback only; no authentication yet. Disable by removing JARVIS_VOICE_ENABLED and restarting. Tests use mocked inference, not real models. Run pytest tests/test_voice.py. Browser capture remains pending.

## Phase 4.3 — Browser microphone

With local transcription enabled, click Start microphone, grant permission, then Stop and transcribe. Recording stops at 30 seconds; Cancel voice discards capture or aborts the browser request. The transcript is appended to the editable draft, never submitted automatically. Audio is converted to mono 16 kHz PCM16 WAV in memory. Browser capture uses the deprecated ScriptProcessorNode as a transitional implementation; AudioWorklet migration and hardware tests remain pending. A 120-second client timeout does not terminate native backend inference. Use a loopback secure context. Test permission denial, cancellation during permission and recording, automatic stop, empty audio, multilingual speech, backend unavailable, navigation lock, and track release. Voice capture is local to the configured backend, but manually submitting the transcript follows chat provider settings. No wake word or background listening.

## Phase 4.4 — Multilingual voice

Speech language can be Automatic (script), English, Hindi or Bengali independently of chat language. Automatic playback splits Latin, Devanagari and Bengali script runs and uses matching localService browser voices. All required voices must exist before playback begins; no remote fallback. Script detection is heuristic, not semantic language identification: romanized Hindi/Bengali require manual pronunciation selection, and Devanagari is not uniquely Hindi. Whisper returns one language label per recording; code-switching accuracy is not guaranteed. The microphone displays this label without changing chat language or automatically submitting text. Test mixed-script playback, missing voices, cancellation mid-queue, explicit pronunciation overrides and transcription language feedback. Real multilingual audio and installed Windows voices are required for acceptance.

## Phase 4.5 — Live microphone visualization

During explicit recording, an AnalyserNode samples RMS and 32 linear FFT bands at up to 20 Hz using reused buffers. The listening orb consumes these values at its existing 30 fps rendering cap; wave amplitude, particle size/radius and radial spectrum respond to audio. Quiet input is indicated after 1.5 seconds below RMS 0.012 (heuristic, not speech detection); it does not stop recording. Meter resets on release, and sampling skips hidden documents. Reduced-motion mode remains static. No microphone analysis during speech synthesis or idle. Test loud/quiet input, cancellation, hidden tab, reduced motion and track release. Hardware and performance measurements pending.

## Phase 4.6 — Foreground wake-word prototype

Install optional dependencies from backend: `python -m pip install -e ".[wake,dev]"`. Provision a trusted compatible Hey JARVIS ONNX model and required openWakeWord feature models separately. Set JARVIS_WAKE_MODEL to the local wake model path. Run `python -m app.wake_listener --listen --threshold 0.65`. Without --listen the microphone is not opened. Ctrl+C stops the listener. A detection closes the stream and prints a notification; manually open the web interface to record a command. No automatic browser handoff, background service, audio storage or command execution. Lower thresholds increase sensitivity; two consecutive predictions and a process-local cooldown are heuristics, not measured false-trigger protection. Avoid simultaneous browser microphone capture. Run `python -m pytest tests/test_wake.py`. Tests cover gate logic only; Windows audio drivers, model assets, dependency installation, real detection accuracy and integration remain unverified. No model assets are bundled.

## Phase 4.7 — Voice lifecycle

Run the foreground listener with --listen --open-browser to open http://127.0.0.1:3000/?wake=1 after detection and native stream closure. Start the frontend beforehand. The query parameter is only a UI hint, not proof of detection or authorization. Click Start microphone explicitly. Capture, speech and chat share a page-local exclusive lease; capture/chat can interrupt speech. Stale releases cannot unlock newer leases. No cross-tab or OS-wide lock, automatic recording, automatic playback or automatic rearming. Browser abort does not guarantee backend inference cancellation. Run lifecycle unit tests with Node 22: `node --experimental-strip-types --test frontend/tests/voiceLifecycle.test.mjs` from repository root. Test actual microphone permission, cancellation, speech interruption, handoff and navigation manually before release.

## Phase 4.8 — Windows desktop shell

Install Node 22, stable Rust MSVC toolchain, Visual Studio C++ Build Tools and WebView2 Runtime. Start the Python backend on 127.0.0.1:8000 separately. In frontend run npm install, then npm run desktop:dev (starts Vite). For a standalone development executable run npm run desktop:build. The bundled UI routes API and event requests to fixed loopback; the backend allows the Windows Tauri HTTP origin. No native plugins or privileged commands are registered. The CSP restricts external connections. The backend remains unauthenticated development-only HTTP, not production security; do not expose it on a network. WebView2 microphone permissions, mixed-content behavior, native build and runtime connectivity require actual Windows verification. Windows Desktop CI compiles the executable and runs voice lifecycle unit tests; it does not launch the GUI. Installer, icons, signing, backend process management and lockfile reproducibility remain pending.

## Phase 4.9 — Desktop interaction

The native tray offers Show JARVIS, Hide JARVIS, Quick voice access, Enable launch at sign-in, Disable launch at sign-in and Quit JARVIS. Ctrl+Shift+J brings the window forward and requests voice access in the mounted chat panel. It never starts recording. Startup registration is only requested by an explicit native menu selection; disable it through the tray before uninstalling. No frontend plugin permissions are granted. Shortcut registration and startup errors currently go to stderr; shortcut is fixed, not configurable. Hide dispatches a cancellation event and the UI also cancels capture/playback on document visibility loss; native event delivery is asynchronous and must be verified on WebView2. Quit exits the desktop process, not the independently launched Python backend or wake listener. Test tray visibility, shortcut collision, quick voice from chat and other workspaces, hide during permission/recording/transcription/playback, startup enable/disable and quit. Windows build and runtime verification remain pending. No automatic microphone activation or background wake service.

## Phase 4.10 — Native desktop actions

The native tray previews four fixed actions: launch Calculator, launch Notepad, show OS/architecture, and check app-data directory metadata. Select an action then the matching Approve menu item within 30 seconds; Reject clears it. Approval is single-use and replaced by a new preview. No frontend IPC, AI tool registration, arbitrary executable, arguments, shell, file content reads or writes beyond the application audit are exposed. Executables resolve through GetSystemDirectoryW. Audit records approval and outcome in desktop-actions.log under app data; approval logging must succeed before execution. The audit is local, not tamper-proof; an outcome logging failure may occur after execution, so do not blindly retry. Rejections are not persisted. File access is metadata-only, not a general restricted file browser. Windows CI now runs cargo test. Native menu state, audit path/reparse-point handling, Windows launch behavior and compilation require verification before release. No elevation requested.

## Phase 4.11 — Windows packaging

From frontend with Node 22, Rust MSVC, Visual Studio C++ Build Tools and Windows SDK installed, run npm install then npm run desktop:package. Tauri generates platform icons from branding/jarvis.svg and builds a current-user NSIS installer under src-tauri/target/release/bundle/nsis. WebView2 offline installer is bundled by configuration. Windows Desktop CI builds, tests and uploads installer EXE plus SHA256 checksum as jarvis-windows-nsis (14-day retention). These are Actions artifacts, not published GitHub Releases. No signing certificate or updater is configured; Windows may warn about unsigned binaries. Do not bypass security warnings. Verify the source and checksum before installation. The installer includes only the desktop UI and native shell, not Python backend, Ollama, Whisper or wake models. Obtain repository source separately, create backend virtual environment, install .[dev] or .[voice,dev] / .[wake,dev] as needed, configure local models, and run uvicorn app.main:app --host 127.0.0.1 --port 8000 from backend. Disable launch at sign-in from tray before uninstalling. Verify install, launch, backend connectivity, microphone, uninstall and leftover app data on a clean Windows VM. No successful installer build or installation has been confirmed yet.

## Phase 4.12 — Release candidate gate

Status: UNVERIFIED; do not merge or publish. Audit fixes include packaged research API routing, WebSocket constructor recovery, hidden-document microphone guard, audio-context cleanup and HTTP origin rejection. Five multilingual unit tests are included in Windows CI alongside lifecycle and Rust tests. Required evidence on the final candidate: green backend regression, frontend build, Windows Rust tests and NSIS artifact generation with checksum; integration smoke test; clean Windows install/launch/uninstall; microphone permissions and real local STT/TTS/wake model tests; tray and approval behavior. Outstanding security review: unauthenticated local backend, audit reparse-point/hardlink and race handling, asynchronous hide cancellation, unsigned installer. No production deployment or automatic agent desktop actions. Keep PR draft until verification is complete. No successful Windows build or installer execution has been established.
