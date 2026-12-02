"""Foreground-only local wake detection; never submits commands."""
import argparse
import os
import webbrowser
from pathlib import Path
from app.core.wake import WakeGate

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--threshold", type=float, default=0.65)
    parser.add_argument("--listen", action="store_true", help="Explicit microphone opt-in")
    parser.add_argument("--open-browser", action="store_true", help="Open local command center after detection")
    args = parser.parse_args()
    if not args.listen:
        parser.error("Microphone disabled; explicitly pass --listen")
    gate = WakeGate(args.threshold)
    model = Path(os.environ.get("JARVIS_WAKE_MODEL", ""))
    if not model.is_file() or model.suffix.lower() != ".onnx":
        parser.error("Configure a trusted local Hey JARVIS ONNX model")
    import numpy as np
    import sounddevice as sd
    from openwakeword.model import Model
    detector = Model(wakeword_models=[str(model)], inference_framework="onnx")
    gate.arm()
    detected = False
    print("Microphone ON — foreground wake detection; Ctrl+C to disable.", flush=True)
    try:
        with sd.RawInputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1280) as stream:
            while gate.armed:
                data, overflow = stream.read(1280)
                if overflow:
                    gate.hits = 0
                    continue
                scores = detector.predict(np.frombuffer(data, dtype=np.int16))
                if len(scores) == 1 and gate.observe(float(next(iter(scores.values())))):
                    detected = True
                    print("Wake word detected. Microphone closing.", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        gate.disarm()
        print("Microphone OFF", flush=True)
    if detected and args.open_browser:
        webbrowser.open("http://127.0.0.1:3000/?wake=1")

if __name__ == "__main__":
    main()
