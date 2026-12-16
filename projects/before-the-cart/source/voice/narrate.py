"""Rebuild the five English clips offline using NumPy and Python.

Default: replay the selected takes. With --synthesize: generate new takes via
Piper and keep them separate. See README.md for versions and source links.
"""
from pathlib import Path
import argparse
import hashlib
import sys
import wave

BASE = Path(__file__).resolve().parent
import numpy as np

MODEL = BASE / "en_US-ljspeech-high.onnx"
SR = 22050
# text, length scale, noise scale, duration noise, original take
LINES = [
    ("What does Costco sell before you even fill a cart?", 1.055, 0.46, 0.39, "B1"),
    ("A membership.", 1.055, 0.46, 0.39, "B2"),
    ("In fiscal twenty twenty-six, membership fees brought in five point nine billion dollars.",
     1.075, 0.56, 0.45, "C3"),
    ("That's less than two percent of revenue.", 1.075, 0.56, 0.45, "C4"),
    ("The worldwide renewal rate? Almost ninety percent.", 1.125, 0.48, 0.35, "D5"),
]


def load_voice():
    from piper_tts import PiperVoice
    verified = {
        MODEL: "5d4f08ba6a2a48c44592eed3ce56bf85e9de3dd4e20df90541ae68a8310c029a",
        MODEL.with_suffix(".onnx.json"): "7e1f4634af596d83cca997fb7a931ba80b70f8a316a2655ee69c55365e0ace14",
    }
    for path, digest in verified.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected checksum for {path.name}")
    voice = PiperVoice.load(MODEL)
    if voice.config.sample_rate != SR:
        raise ValueError("Unexpected model sample rate")
    return voice


def record(voice, text, length, noise, duration_noise):
    from piper_tts import SynthesisConfig
    config = SynthesisConfig(length_scale=length, noise_scale=noise,
                             noise_w_scale=duration_noise, normalize_audio=True)
    sounds = []
    for chunk in voice.synthesize(text, syn_config=config):
        x = chunk.audio_float_array.astype("float64")
        active = np.flatnonzero(abs(x) > 0.0025)
        x = x[max(0, active[0] - round(0.024 * SR)):active[-1] + round(0.061 * SR)].copy()
        x[:55] *= np.linspace(0, 1, 55)
        x[-165:] *= np.linspace(1, 0, 165)
        if sounds:
            sounds.append(np.zeros(round(0.100 * SR)))
        sounds.append(x)
    return 0.60 * np.concatenate(sounds)


def read(path):
    with wave.open(str(path), "rb") as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (SR, 1, 2):
            raise ValueError("Input must be 22.05 kHz mono PCM16")
        return np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype("float64") / 32768


def write(path, x, rate):
    path.parent.mkdir(parents=True, exist_ok=True)
    if abs(x).max() >= 1:
        raise ValueError("Clipping")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.rint(x * 32767).astype("<i2").tobytes())


def resample(x):
    # Polyphase sinc interpolation. The exact rate ratio is 320 / 147.
    n = round(len(x) * 320 / 147)
    taps = np.arange(-56, 57)
    t = taps[None, :] - np.arange(320)[:, None] / 320
    window = np.i0(10 * np.sqrt(np.maximum(0, 1 - (t / 56) ** 2))) / np.i0(10)
    kernel = np.sinc(t) * window
    kernel /= kernel.sum(axis=1, keepdims=True)
    padded = np.pad(x, (56, 57))
    out = np.empty(n)
    for phase in range(320):
        index = (np.arange(phase, n, 320) * 147) // 320 + 56
        out[phase::320] = np.sum(padded[index[:, None] + taps[None, :]] * kernel[phase], axis=1)
    return out


def render(x, take):
    # Only this selected take has a verified quiet interval here.
    if take == "C3":
        a, b = round(3.250 * SR), round(3.450 * SR)
        if abs(x[a:b]).max() >= 0.008:
            raise ValueError("Check the silence after fees before editing")
        x[a-80:a] *= np.linspace(1, 0, 80)
        x[b:b+80] *= np.linspace(0, 1, 80)
        x = np.concatenate((x[:a], x[b:]))
    if take == "D5":
        x = np.pad(x, (round(0.015 * SR), 0))
    y = resample(x)
    y *= 10 ** (-6 / 20) / abs(y).max()
    return y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthesize", action="store_true", help="generate new readings into rerender/")
    parser.add_argument("--out", type=Path, help="override the output folder")
    args = parser.parse_args()
    voice = load_voice() if args.synthesize else None
    samples = BASE / "takes"
    out = BASE.parent / "narration"
    if voice is not None:
        samples = BASE / "rerender" / "takes"
        out = BASE / "rerender" / "narration"
    if args.out:
        out = args.out
    total = 0
    for i, (text, length, noise, duration_noise, take) in enumerate(LINES, 1):
        source = samples / f"{take}.wav"
        if voice is not None:
            write(source, record(voice, text, length, noise, duration_noise), SR)
        result = render(read(source), take if voice is None else None)
        target = out / f"{i:02}.wav"
        write(target, result, 48000)
        total += len(result)
        print(f"{target.name}  {len(result)} samples  {len(result) / 48000:.6f} s")
    print(f"Total  {total / 48000:.6f} s")


if __name__ == "__main__":
    main()
