#!/usr/bin/env python3
"""Builds the hip-hop synth sounds into web/tones.
Recorded: Rhodes electric piano (jRhodes3d by J. Learman, samples CC BY) and upright bass
(D. Smolken's Rubner double bass, CC0). Made from scratch here: 808 sub, brass stab, orchestra hit, vibes.
Usage: make_hiphop.py <jlearman.jRhodes3d clone> <dsmolken.double-bass clone>"""
import pathlib, subprocess, sys, wave
import numpy as np

SR = 22050
rhodes, upright = (pathlib.Path(a).resolve() for a in sys.argv[1:3])
out = pathlib.Path(__file__).resolve().parent.parent / "web" / "tones"
rng = np.random.default_rng(94)

def recorded(repo, path):
    blob = subprocess.run(["git", "-C", str(repo), "show", "HEAD:" + path], capture_output=True, check=True).stdout
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         input=blob, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).astype(float)
    return a[np.argmax(np.abs(a) > np.abs(a).max() * 0.04):]

def save(name, a, secs, fade=0.25):
    a = a[:int(SR * secs)].copy()
    n = int(SR * fade); a[-n:] *= np.linspace(1, 0, n)
    k = int(SR * 0.003); a[:k] *= np.linspace(0, 1, k)
    a *= 0.9 / np.abs(a).max()
    with wave.open(str(out / (name + ".wav")), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype("<i2").tobytes())

def t_(secs): return np.arange(int(SR * secs)) / SR
def hz(midi): return 440 * 2 ** ((midi - 69) / 12)

def saw(f, t, top=7000):
    """a sawtooth built from harmonics, so it does not alias"""
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, int(top / f) + 1))

def lowpass(a, cut):
    y, s = np.empty_like(a), 0.0
    k = 1 - np.exp(-2 * np.pi * np.broadcast_to(cut, a.shape) / SR)
    for i in range(len(a)):
        s += k[i] * (a[i] - s); y[i] = s
    return y

save("rhodes", recorded(rhodes, "jRhodes3d-mono/A_062__D4_3.flac"), 2.5, 0.5)
save("upright", np.tanh(1.6 * recorded(upright, "pizz/pizz_c3_ma.wav") /
                        np.abs(recorded(upright, "pizz/pizz_c3_ma.wav")).max()), 2.0, 0.4)

# 808: a sine that drops onto its note, driven so small speakers can hear it
t = t_(2.0); f0 = hz(48)
phase = 2 * np.pi * np.cumsum(f0 * (1 + 2.2 * np.exp(-t / 0.025))) / SR
save("sub808", np.tanh(2.6 * np.sin(phase) * np.exp(-t / 0.85)), 2.0, 0.3)

# brass stab: detuned saws with a filter that snaps open and closes
t = t_(0.9); f0 = hz(60)
raw = sum(saw(f0 * d, t) for d in (0.993, 1.0, 1.008)) + 0.5 * saw(f0 / 2, t)
env = np.minimum(1, t / 0.02) * np.exp(-t / 0.42)
cut = 500 + 3800 * np.minimum(1, t / 0.045) * np.exp(-t / 0.3)
save("brass", np.tanh(0.8 * lowpass(raw, cut) * env), 0.9, 0.15)

# orchestra hit: the root in several octaves with a fifth, plus a crash of noise
t = t_(0.8); f0 = hz(60)
raw = sum(g * saw(f0 * r * d, t, 6000) for r, g in ((0.5, 1), (1, 1), (1.4983, .6), (2, .7), (4, .35))
          for d in (0.994, 1.006))
noise = rng.uniform(-1, 1, len(t))
raw = raw * np.exp(-t / 0.2) + 7 * lowpass(noise, 2500.0) * np.exp(-t / 0.06)
save("orch", np.tanh(0.5 * lowpass(raw, 900 + 5000 * np.exp(-t / 0.18))), 0.8, 0.2)

# vibes: a struck bar, its two upper ringing tones and the motor's wobble
t = t_(2.4); f0 = hz(72)
bar = (np.sin(2 * np.pi * f0 * t) * np.exp(-t / 1.1) + 0.28 * np.sin(2 * np.pi * f0 * 3.93 * t) * np.exp(-t / 0.25)
       + 0.1 * np.sin(2 * np.pi * f0 * 9.2 * t) * np.exp(-t / 0.07))
save("vibes", bar * (1 - 0.35 * (0.5 - 0.5 * np.cos(2 * np.pi * 5.2 * t))), 2.4, 0.4)
