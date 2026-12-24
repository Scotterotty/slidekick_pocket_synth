#!/usr/bin/env python3
"""Builds the Boom bap drum kit from public-domain (CC0) Sonic Pi drum hits: layered, driven,
dulled and dropped to 12 bits, like an old sampler. Usage: make_boombap.py <sonic-pi-samples/samples>"""
import array, math, pathlib, random, subprocess, sys, wave

SR = 22050
src = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(__file__).resolve().parent.parent / "web" / "kits"

def load(name, speed=1.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src / (name + ".ogg")), "-af",
                          "aresample=%d,asetrate=%d,aresample=%d" % (SR, int(SR * speed), SR),
                          "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = array.array("f"); a.frombytes(raw)
    peak = max(abs(v) for v in a) or 1
    start = next(i for i, v in enumerate(a) if abs(v) > peak * 0.05)
    return [v / peak for v in a[start:]]

def lowpass(x, hz):
    k, y, a = 1 - math.exp(-2 * math.pi * hz / SR), [], 0.0
    for v in x:
        a += k * (v - a); y.append(a)
    return y

def highpass(x, hz):
    return [v - l for v, l in zip(x, lowpass(x, hz))]

def finish(name, layers, secs, drive, top):
    n = int(SR * secs)
    mix = [sum(g * (l[i] if i < len(l) else 0) for g, l in layers) for i in range(n)]
    peak = max(abs(v) for v in mix) or 1
    mix = [math.tanh(drive * v / peak) for v in mix]
    mix = lowpass(mix, top)
    peak = max(abs(v) for v in mix) or 1
    fade = int(SR * 0.03)
    pcm = array.array("h")
    for i, v in enumerate(mix):
        v = round(v / peak * 0.9 * 2047) / 2047          # 12-bit grit
        v *= min(1.0, (n - i) / fade)
        pcm.append(int(v * 32767))
    with wave.open(str(out / ("boombap-" + name + ".wav")), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

random.seed(90)
finish("kick", [(1.0, load("bd_fat", 0.92)), (0.7, lowpass(load("drum_heavy_kick", 0.9), 900))], 0.42, 2.4, 3800)
crack = load("sn_dolf", 0.94)
dust = highpass([random.uniform(-1, 1) * math.exp(-i / (SR * 0.07)) for i in range(int(SR * 0.3))], 1500)
finish("snare", [(0.9, crack), (0.7, load("drum_snare_hard", 0.88)), (0.22, dust)], 0.34, 2.2, 7000)
finish("hat", [(1.0, highpass(load("drum_cymbal_closed", 0.82), 3500))], 0.11, 1.5, 7500)
