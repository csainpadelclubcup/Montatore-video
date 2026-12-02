"""Musica originale sintetizzata (nessun brano protetto)."""
import numpy as np
import wave

SR = 44100
RNG = np.random.default_rng(7)

# progressioni in minore (gradi in semitoni dalla tonica): i - VI - III - VII
PROG = [(0, 3, 7), (-4, 0, 3), (3, 7, 10), (-2, 2, 5)]

STILI = {
    #        kick          snare   hat  bass    pad   arp    crush
    "edm":       dict(kick=[0, 1, 2, 3], snare=[1, 3], hat=8, bass="8th", pad=0.25, arp=0.18, crush=False),
    "cinematic": dict(kick=[0, 2.5],     snare=[2],    hat=0, bass="long", pad=0.45, arp=0.10, crush=False),
    "glitch":    dict(kick=[0, 1, 2, 3], snare=[1, 3], hat=16, bass="8th", pad=0.15, arp=0.22, crush=True),
    "chill":     dict(kick=[0, 2.5],     snare=[1, 3], hat=8, bass="long", pad=0.35, arp=0.14, crush=False),
    "groove":    dict(kick=[0, 1.5, 2, 3], snare=[1, 3], hat=8, bass="syn", pad=0.22, arp=0.12, crush=False),
}


def _env(n, a, d):
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-t / d)
    return e


def _kick():
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    f = 45 + 80 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * _env(n, 0.002, 0.12) * 1.0


def _noise_hit(dur, decay, hp):
    n = int(dur * SR)
    x = RNG.standard_normal(n)
    if hp:
        x = np.diff(np.concatenate([[0], x]))
    else:
        x = np.convolve(x, np.ones(6) / 6, "same")
    return x * _env(n, 0.001, decay)


def _tone(freq, dur, kind="saw", harm=8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "sine":
        return np.sin(2 * np.pi * freq * t)
    if kind == "square":
        return np.sign(np.sin(2 * np.pi * freq * t)) * 0.6
    y = np.zeros(n)
    for k in range(1, harm + 1):
        y += np.sin(2 * np.pi * freq * k * t) / k
    return y * 0.6


def _add(buf, sig, pos):
    i = int(pos * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


def _whoosh(dur=0.7):
    n = int(dur * SR)
    x = RNG.standard_normal(n)
    y = np.zeros(n)
    acc = 0.0
    for i in range(n):  # filtro passa-basso che si apre e si chiude
        p = i / n
        c = 0.02 + 0.5 * np.sin(np.pi * p) ** 2
        acc += c * (x[i] - acc)
        y[i] = acc
    return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * 1.4


def genera(stile, bpm, durata, tagli=(), tonica=57, out=None):
    """Crea una traccia stereo di `durata` secondi. `tagli`: istanti dei cambi scena."""
    st = STILI[stile]
    n = int(durata * SR) + SR
    drums = np.zeros(n)
    mel = np.zeros(n)
    beat = 60.0 / bpm
    bar = beat * 4
    kick, snare, hat = _kick(), _noise_hit(0.2, 0.06, False), _noise_hit(0.05, 0.012, True)
    nbar = int(durata / bar) + 1
    for b in range(nbar):
        t0 = b * bar
        chord = PROG[b % 4]
        intro = b == 0
        if not intro:
            for k in st["kick"]:
                _add(drums, kick * 0.9, t0 + k * beat)
            for s in st["snare"]:
                _add(drums, snare * 0.55, t0 + s * beat)
            if st["hat"]:
                step = bar / st["hat"]
                for h in range(st["hat"]):
                    _add(drums, hat * (0.22 if h % 2 else 0.12), t0 + h * step)
        root = 440 * 2 ** ((tonica + chord[0] - 69 - 12) / 12)
        if st["bass"] == "8th" and not intro:
            for e in range(8):
                _add(mel, _tone(root, beat / 2 * 0.9, "saw", 5) * _env(int(beat / 2 * 0.9 * SR), 0.005, 0.12) * 0.35, t0 + e * beat / 2)
        elif st["bass"] == "syn" and not intro:
            for e in (0, 0.75, 1.5, 2.5, 3, 3.5):
                _add(mel, _tone(root, beat * 0.45, "saw", 5) * _env(int(beat * 0.45 * SR), 0.005, 0.1) * 0.38, t0 + e * beat)
        else:
            _add(mel, _tone(root, bar, "saw", 4) * _env(int(bar * SR), 0.05, bar * 0.6) * 0.3, t0)
        # pad
        pad = np.zeros(int(bar * SR))
        for iv in chord:
            f = 440 * 2 ** ((tonica + iv - 69) / 12)
            pad += _tone(f, bar, "sine") + _tone(f * 1.004, bar, "sine")
        a = np.minimum(1, np.arange(len(pad)) / (0.4 * SR)) * np.minimum(1, (len(pad) - np.arange(len(pad))) / (0.2 * SR))
        _add(mel, pad * a * st["pad"] * 0.25, t0)
        # arpeggio
        if st["arp"] and not intro:
            notes = [chord[0], chord[1], chord[2], chord[1] + 12]
            for e in range(16):
                f = 440 * 2 ** ((tonica + 12 + notes[e % 4] - 69) / 12)
                d = bar / 16
                kind = "square" if st["crush"] else "saw"
                _add(mel, _tone(f, d * 0.8, kind, 3) * _env(int(d * 0.8 * SR), 0.003, 0.05) * st["arp"], t0 + e * d)
    if st["crush"]:
        mel = np.round(mel * 12) / 12
    fx = np.zeros(n)
    w = _whoosh()
    for t in tagli:
        _add(fx, w * 0.5, max(0, t - 0.35))
        _add(fx, kick * 0.6, t)
    mix = drums * 0.8 + mel + fx
    mix = mix[: int(durata * SR)]
    mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.6) * 0.85
    fade = int(1.2 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix[: int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))
    # stereo leggero: ritardo sul canale destro della parte melodica
    right = mix.copy()
    stereo = np.stack([mix, right], 1)
    if out:
        pcm = (stereo * 32767).astype(np.int16)
        with wave.open(out, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
    return stereo
