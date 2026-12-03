"""Montatore automatico di videoclip - Sport & Services Padel.

Uso:
  python monta.py --video in.mp4 --descrizione "Lamberto Grutter, maglia nera, diritto a rimbalzo, 0:12-0:18"
                  --durata 30 --modello spot [--musica brano.mp3] --out clip.mp4
"""
import argparse
import math
import os
import re
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modelli import MODELLI  # noqa: E402
import musica  # noqa: E402

W, H, FPS = 1280, 720, 30
QUI = os.path.dirname(os.path.abspath(__file__))
F_ANTON = os.path.join(QUI, "fonts", "Anton-Regular.ttf")
F_MONT = os.path.join(QUI, "fonts", "Montserrat.ttf")
INTRO, OUTRO = 2.5, 4.0
SCENA = {15: 2.4, 30: 3.4, 45: 4.2, 60: 5.0}


# ---------------------------------------------------------------- utilità
def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def bgr(h):
    r, g, b = hexrgb(h)
    return np.array([b, g, r], np.float32)


def ease(p):
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def font(path, size, peso=None):
    f = ImageFont.truetype(path, size)
    if peso:
        try:
            f.set_variation_by_name(peso)
        except Exception:
            pass
    return f


def secondi(s):
    s = s.replace(",", ".")
    if ":" in s:
        m, x = s.split(":", 1)
        return int(m) * 60 + float(x)
    return float(s)


def leggi_durata(s):
    s = str(s).strip().lower()
    mappa = {"a": 15, "b": 30, "c": 45, "d": 60}
    if s[:1] in mappa and (len(s) == 1 or not s[1].isalnum()):
        return mappa[s[:1]]
    if "minut" in s:
        return 60
    n = re.findall(r"\d+", s)
    v = int(n[0]) if n else 30
    return min([15, 30, 45, 60], key=lambda x: abs(x - v))


# ---------------------------------------------------------------- descrizione
COLORI = {
    "ross": [((0, 120, 70), (10, 255, 255)), ((170, 120, 70), (180, 255, 255))],
    "arancio": [((10, 120, 100), (22, 255, 255))],
    "giall": [((22, 100, 100), (35, 255, 255))],
    "verd": [((36, 80, 50), (85, 255, 255))],
    "azzurr": [((86, 80, 80), (100, 255, 255))],
    "celest": [((86, 60, 100), (100, 255, 255))],
    "blu": [((100, 120, 40), (130, 255, 255))],
    "viol": [((130, 60, 50), (150, 255, 255))],
    "ros": [((145, 50, 120), (170, 255, 255))],
    "fucsi": [((145, 80, 100), (170, 255, 255))],
    "bianc": [((0, 0, 200), (180, 40, 255))],
    "grigi": [((0, 0, 90), (180, 40, 180))],
    "ner": [((0, 0, 0), (180, 255, 50))],
}


def leggi_correzioni(testo):
    """titolo: X | slide N: TESTO | togli slide N | fermo M:SS (tempo della clip)."""
    corr = dict(titolo=None, parole={}, togli=set(), fermi=[])
    m = re.search(r"titolo\s*:\s*([^,;\n]+)", testo, re.I)
    if m:
        corr["titolo"] = m.group(1).strip()
        testo = testo.replace(m.group(0), "")
    for m in list(re.finditer(r"(?:togli|elimina|leva)\s+(?:la\s+)?slide\s*(\d+)", testo, re.I)):
        corr["togli"].add(int(m.group(1)))
        testo = testo.replace(m.group(0), "")
    for m in list(re.finditer(r"slide\s*(\d+)\s*:\s*([^,;\n]+)", testo, re.I)):
        v = m.group(2).strip()
        if re.fullmatch(r"(togli|elimina|leva)(la)?", v, re.I):
            corr["togli"].add(int(m.group(1)))
        elif not re.fullmatch(r"ok", v, re.I):
            corr["parole"][int(m.group(1))] = v
        testo = testo.replace(m.group(0), "")
    for m in list(re.finditer(r"fermo(?:\s+immagine)?\s*(?:a|al)?\s*(?:secondo\s*)?(\d{1,2}:\d{2}(?:[.,]\d+)?|\d+(?:[.,]\d+)?)", testo, re.I)):
        corr["fermi"].append(secondi(m.group(1)))
        testo = testo.replace(m.group(0), "")
    return corr, testo


RX_RALL = re.compile(r"\s*\b(?:(?:da|a|al|in|con)\s+)?(?:il\s+)?(?:rallentatore|ralenti|slow[\s-]?motion)\b", re.I)


def pulisci(t):
    """Toglie "da rallentatore" (e simili) da titoli e didascalie."""
    return re.sub(r"\s{2,}", " ", RX_RALL.sub("", t or "")).strip(" .,;-")


def leggi_descrizione(testo):
    corr, testo = leggi_correzioni(testo or "")
    testo = RX_RALL.sub("", testo)
    if corr["titolo"]:
        corr["titolo"] = pulisci(corr["titolo"])
    corr["parole"] = {k: pulisci(v) for k, v in corr["parole"].items()}
    rx = r"(?:\b(?:da|dal|dai|dallo)\s+)?(\d{1,2}:\d{2}(?:[.,]\d+)?|\d+(?:[.,]\d+)?)\s*(?:-|–|\ba\b|\bal\b|\bai\b|\s)\s*(\d{1,2}:\d{2}(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    seg = []
    for a, b in re.findall(rx, testo):
        x, y = secondi(a), secondi(b)
        if y > x:
            seg.append((x, y))
    resto = re.sub(rx, "", testo)
    parti = [p.strip(" .;") for p in re.split(r"[,;\n]", resto) if p.strip(" .;")]
    colore, altri = None, []
    for p in parti:
        pl = p.lower()
        if "magli" in pl or "t-shirt" in pl or "divisa" in pl:
            for k in COLORI:
                if re.search(r"\b" + k, pl):
                    colore = k
                    break
        else:
            altri.append(p)
    nome = altri[0] if altri else ""
    colpo = altri[1] if len(altri) > 1 else ""
    return dict(nome=nome, colpo=colpo, colore=colore, segmenti=seg, corr=corr)


# ---------------------------------------------------------------- video
class Sorgente:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        n = self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
        self.durata = n / self.fps if n else 0
        ok, f = self.cap.read()
        if not ok:
            raise SystemExit("Video non leggibile")
        self.h, self.w = self._norm(f).shape[:2]

    def _norm(self, f):
        h, w = f.shape[:2]
        if max(h, w) > 1920:
            s = 1920 / max(h, w)
            f = cv2.resize(f, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        return f

    def leggi(self, t, dur):
        """Fotogrammi da t per dur secondi, portati a 30 fps."""
        self.cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t) * 1000)
        n = max(1, int(round(dur * self.fps)) + 1)
        out = []
        for _ in range(n):
            ok, f = self.cap.read()
            if not ok:
                break
            out.append(self._norm(f))
        if not out:
            raise SystemExit("Nessun fotogramma letto a %.1f s" % t)
        k = max(1, int(round(dur * FPS)) + 1)
        idx = [min(len(out) - 1, int(i * self.fps / FPS)) for i in range(k)]
        return [out[i] for i in idx]


def centri(frames, colore):
    """Posizione del giocatore in ogni fotogramma (colore maglia o movimento)."""
    s = 320 / frames[0].shape[1]
    prev, prevg, res = None, None, []
    for f in frames:
        small = cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if colore:
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            m = np.zeros(hsv.shape[:2], np.uint8)
            for lo, hi in COLORI[colore]:
                m |= cv2.inRange(hsv, lo, hi)
        else:
            g = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
            m = np.zeros_like(g) if prevg is None else (cv2.absdiff(g, prevg) > 18).astype(np.uint8) * 255
            prevg = g
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(m)
        best, bs = None, 0
        for i in range(1, n):
            a = st[i, cv2.CC_STAT_AREA]
            if a < 15:
                continue
            c = cen[i]
            d = 0 if prev is None else math.hypot(c[0] - prev[0], c[1] - prev[1])
            sc = a * math.exp(-d / 60)
            if sc > bs:
                best, bs = c, sc
        if best is not None:
            prev = best if prev is None else (prev[0] * 0.6 + best[0] * 0.4, prev[1] * 0.6 + best[1] * 0.4)
        res.append(None if prev is None else (prev[0] / s, prev[1] / s))
    # riempi i buchi e smussa
    first = next((r for r in res if r is not None), (frames[0].shape[1] / 2, frames[0].shape[0] / 2))
    last, out = first, []
    for r in res:
        last = r or last
        out.append(last)
    xs = np.array([p[0] for p in out])
    ys = np.array([p[1] for p in out])
    k = 9
    if len(xs) > k:
        ker = np.ones(k) / k
        xs = np.convolve(np.pad(xs, k // 2, mode="edge"), ker, "valid")
        ys = np.convolve(np.pad(ys, k // 2, mode="edge"), ker, "valid")
    return list(zip(xs, ys))


def ritaglia(f, c, bw, bh, zoom):
    hf, wf = f.shape[:2]
    ch = hf * zoom
    cw = ch * bw / bh
    if cw > wf:
        cw = wf
        ch = cw * bh / bw
    if ch > hf:
        ch = hf
        cw = ch * bw / bh
    x0 = int(min(max(c[0] - cw / 2, 0), wf - cw))
    y0 = int(min(max(c[1] - ch * 0.5, 0), hf - ch))
    return cv2.resize(f[y0:y0 + int(ch), x0:x0 + int(cw)], (bw, bh), interpolation=cv2.INTER_AREA)


def scegli_automatico(src, n, d):
    """Senza secondi indicati: i momenti con più movimento."""
    step = 0.2
    sc, g0 = [], None
    t = 0.0
    while t < src.durata - 0.1:
        src.cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = src.cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(f, (160, 90)), cv2.COLOR_BGR2GRAY)
        sc.append(0 if g0 is None else float(np.mean(cv2.absdiff(g, g0))))
        g0 = g
        t += step
    sc = np.array(sc or [0])
    w = max(1, int(d / step))
    mov = np.convolve(sc, np.ones(w), "valid") if len(sc) >= w else np.array([sc.sum()])
    scelte = []
    for _ in range(n):
        if not len(mov) or mov.max() <= -1:
            break
        i = int(np.argmax(mov))
        scelte.append(i * step)
        mov[max(0, i - w):i + w] = -1
    if not scelte:
        scelte = [0.0]
    return sorted((s, min(src.durata, s + d + 0.3)) for s in scelte)


# ---------------------------------------------------------------- grafica
def maschera(forma, bw, bh, bordo=7):
    s = 2
    W2, H2 = bw * s, bh * s
    m = np.zeros((H2, W2), np.uint8)
    o = np.zeros((H2, W2), np.uint8)
    b = bordo * s
    if forma == "circle":
        cv2.circle(m, (W2 // 2, H2 // 2), min(W2, H2) // 2 - b, 255, -1, cv2.LINE_AA)
        cv2.circle(o, (W2 // 2, H2 // 2), min(W2, H2) // 2 - b, 255, b, cv2.LINE_AA)
    else:
        if forma == "hexagon":
            pts = [(0.25, 0), (0.75, 0), (1, 0.5), (0.75, 1), (0.25, 1), (0, 0.5)]
        elif forma == "diamond":
            pts = [(0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]
        elif forma == "parallelogram":
            pts = [(0.15, 0), (1, 0), (0.85, 1), (0, 1)]
        else:
            pts = None
        if pts:
            p = np.array([[b + x * (W2 - 2 * b), b + y * (H2 - 2 * b)] for x, y in pts], np.int32)
            cv2.fillPoly(m, [p], 255, cv2.LINE_AA)
            cv2.polylines(o, [p], True, 255, b, cv2.LINE_AA)
        else:  # rettangolo arrotondato
            r = int(min(W2, H2) * 0.07)
            im = Image.new("L", (W2, H2), 0)
            dr = ImageDraw.Draw(im)
            dr.rounded_rectangle([b, b, W2 - b, H2 - b], r, fill=255)
            m = np.array(im)
            im2 = Image.new("L", (W2, H2), 0)
            ImageDraw.Draw(im2).rounded_rectangle([b // 2, b // 2, W2 - b // 2, H2 - b // 2], r + b // 2, outline=255, width=b)
            o = np.array(im2)
    m = cv2.resize(m, (bw, bh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    o = cv2.resize(o, (bw, bh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return m[..., None], o[..., None]


def sfondo(mod):
    c1, c2 = bgr(mod["bg"][0]), bgr(mod["bg"][1])
    ww = W + 240
    y = np.linspace(0, 1, H)[:, None, None]
    x = np.linspace(0, 1, ww)[None, :, None]
    img = c1 * (1 - y) + c2 * y
    img = img * (1 - 0.25 * np.abs(x - 0.5))
    col, a = mod["linee"]
    if a > 0:
        lay = np.zeros((H, ww), np.uint8)
        for k in range(-H, ww, 240):
            cv2.line(lay, (k, H), (k + H, 0), 255, 2, cv2.LINE_AA)
        img = img * (1 - lay[..., None] / 255 * a) + bgr(col) * (lay[..., None] / 255 * a)
    return np.clip(img, 0, 255).astype(np.uint8)


SPORT = "Padel"


def logo(larghezza):
    """Logo ufficiale Sport & Services Padel / Tennis (fondo trasparente)."""
    im = Image.open(os.path.join(QUI, "logo_tennis.png" if SPORT == "Tennis" else "logo.png")).convert("RGBA")
    h = int(im.height * larghezza / im.width)
    return im.resize((larghezza, h), Image.LANCZOS)


def strato_testo(elementi):
    """elementi: lista di (testo, font, colore, (x, y)) o ('LINEA', larghezza, spessore, colore, (x, y))."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for e in elementi:
        if e[0] == "LINEA":
            _, lw, sp, col, (x, y) = e
            d.rectangle([x - lw / 2, y - sp / 2, x + lw / 2, y + sp / 2], fill=hexrgb(col) + (255,))
        elif e[0] == "IMG":
            _, img, (x, y) = e
            im.alpha_composite(img, (int(x - img.width / 2), int(y - img.height / 2)))
        else:
            t, f, col, (x, y) = e
            d.text((x, y), t, font=f, fill=hexrgb(col) + (255,), anchor="mm")
    a = np.array(im)
    ys, xs = np.where(a[..., 3] > 0)
    if not len(xs):
        return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgb = a[y0:y1, x0:x1, :3][..., ::-1].astype(np.float32)
    al = a[y0:y1, x0:x1, 3:].astype(np.float32) / 255
    return dict(rgb=rgb, a=al, x=x0, y=y0)


def incolla(F, img, alpha, x, y):
    h, w = img.shape[:2]
    x, y = int(x), int(y)
    ax0, ay0 = max(0, -x), max(0, -y)
    bx0, by0 = max(0, x), max(0, y)
    bx1, by1 = min(W, x + w), min(H, y + h)
    if bx1 <= bx0 or by1 <= by0:
        return
    reg = F[by0:by1, bx0:bx1].astype(np.float32)
    im = img[ay0:ay0 + by1 - by0, ax0:ax0 + bx1 - bx0]
    al = alpha[ay0:ay0 + by1 - by0, ax0:ax0 + bx1 - bx0]
    F[by0:by1, bx0:bx1] = (reg * (1 - al) + im * al).astype(np.uint8)


def testo_su(F, lay, dx=0, dy=0, op=1.0):
    if lay is None or op <= 0:
        return
    incolla(F, lay["rgb"], lay["a"] * op, lay["x"] + dx, lay["y"] + dy)


def adatta(testo, path, size, maxw, peso=None):
    while size > 20:
        f = font(path, size, peso)
        if f.getbbox(testo)[2] <= maxw:
            return f
        size -= 4
    return font(path, size, peso)


# ---------------------------------------------------------------- transizioni
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
XN, YN = (XX - W / 2) / (W / 2), (YY - H / 2) / (H / 2)


def transizione(tipo, F, B, p, rng):
    """Rivela F sopra B con avanzamento p (0..1)."""
    if p >= 1:
        return F
    e = ease(p)
    if tipo == "zoom":
        s = 0.75 + 0.25 * e
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
        Fz = cv2.warpAffine(F, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        return cv2.addWeighted(Fz, e, B, 1 - e, 0)
    if tipo == "glitch":
        out = F.copy()
        amp = int((1 - e) * 60)
        for _ in range(10):
            y0 = rng.integers(0, H - 20)
            hh = rng.integers(8, 60)
            out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], rng.integers(-amp - 1, amp + 1), axis=1)
        o = int((1 - e) * 18)
        out[..., 2] = np.roll(out[..., 2], o, axis=1)
        out[..., 0] = np.roll(out[..., 0], -o, axis=1)
        return cv2.addWeighted(out, min(1, e * 1.5), B, 1 - min(1, e * 1.5), 0)
    if tipo == "fade":
        return cv2.addWeighted(F, e, B, 1 - e, 0)
    if tipo == "iris":
        m = np.sqrt(XN ** 2 * (W / H) ** 2 + YN ** 2) - e * 2.2
    elif tipo == "hex":
        ax, ay = np.abs(XN * W / H), np.abs(YN)
        m = np.maximum(ax * 0.866 + ay * 0.5, ay) - e * 2.2
    elif tipo == "diag":
        m = (XX / W + YY / H) / 2 - (e * 1.3 - 0.15)
    else:  # blinds
        m = (YY / H * 10) % 1 - e
    M = np.clip(0.5 - m * 25, 0, 1)[..., None]
    return (F * M + B * (1 - M)).astype(np.uint8)


# ---------------------------------------------------------------- scene
class Encoder:
    def __init__(self, path):
        self.p = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
             "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", path],
            stdin=subprocess.PIPE)

    def scrivi(self, f):
        self.p.stdin.write(f.tobytes())

    def chiudi(self):
        self.p.stdin.close()
        self.p.wait()


class Montatore:
    def __init__(self, mod, info, logo_img):
        self.mod, self.info, self.logo = mod, info, logo_img
        self.bg = sfondo(mod)
        self.rng = np.random.default_rng(3)
        self.t = 0.0

    def fondo(self):
        off = int(self.t * 25) % 240
        return self.bg[:, off:off + W].copy()

    def _avanza(self):
        self.t += 1 / FPS

    def intro(self, enc):
        m, inf = self.mod, self.info
        titolo = (inf["corr"]["titolo"] or inf["colpo"] or SPORT).upper()
        fT = adatta(titolo, F_ANTON, 104, 1100)
        lg = strato_testo([("IMG", logo(560), (W / 2, 175))])
        tt = strato_testo([(titolo, fT, m["testo"], (W / 2, 365))])
        tw = fT.getbbox(titolo)[2] + 60
        nm = strato_testo([(inf["nome"] or "Sport & Services", font(F_MONT, 34, "SemiBold"), m["accento2"], (W / 2, 482))])
        sub = strato_testo([(SPORT + " School · Sport & Services", font(F_MONT, 25, "Medium"), "#c9d2e3", (W / 2, 532))])
        n = int(INTRO * FPS)
        for i in range(n):
            t = i / FPS
            F = self.fondo()
            p = ease(t / 0.45)
            testo_su(F, lg, dy=(1 - p) * -40, op=p)
            p = ease((t - 0.2) / 0.45)
            testo_su(F, tt, dy=(1 - p) * 50, op=p)
            p = ease((t - 0.4) / 0.4)
            if p > 0:
                lw = tw * p
                cv2.rectangle(F, (int(W / 2 - lw / 2), 432), (int(W / 2 + lw / 2), 438), [int(c) for c in bgr(m["accento"])], -1)
            testo_su(F, nm, op=ease((t - 0.6) / 0.4))
            testo_su(F, sub, op=ease((t - 0.8) / 0.4))
            if t > INTRO - 0.25:
                F = transizione("fade", self.fondo(), F, (t - (INTRO - 0.25)) / 0.25, self.rng)
            if m.get("bande"):
                F[:70] = 0
                F[-70:] = 0
            enc.scrivi(F)
            self._avanza()

    def outro(self, enc):
        m = self.mod
        lg = strato_testo([("IMG", logo(640), (W / 2, 150))])
        t1 = strato_testo([("VIENI A GIOCARE CON NOI!", font(F_ANTON, 70), m["testo"], (W / 2, 330))])
        t2 = strato_testo([(SPORT.upper() + " SCHOOL · SPORT & SERVICES", font(F_MONT, 26, "SemiBold"), m["accento"], (W / 2, 418))])
        t3 = strato_testo([("sportandservicespadel.it", font(F_MONT, 30, "SemiBold"), m["testo"], (W / 2, 510))])
        t4 = strato_testo([("sportandservices@libero.it  ·  Tel. 393 330 3652", font(F_MONT, 26, "Medium"), m["testo"], (W / 2, 560))])
        n = int(OUTRO * FPS)
        for i in range(n):
            t = i / FPS
            F = self.fondo()
            pe = ease(t / 0.5)
            testo_su(F, lg, op=pe, dy=(1 - pe) * -25)
            pe = ease((t - 0.3) / 0.45)
            testo_su(F, t1, op=pe, dy=(1 - pe) * 40)
            p = ease((t - 0.6) / 0.4)
            if p > 0:
                lw = 520 * p
                cv2.rectangle(F, (int(W / 2 - lw / 2), 380), (int(W / 2 + lw / 2), 384), [int(c) for c in bgr(m["accento"])], -1)
            testo_su(F, t2, op=ease((t - 0.8) / 0.4))
            testo_su(F, t3, op=ease((t - 1.1) / 0.4))
            testo_su(F, t4, op=ease((t - 1.3) / 0.4))
            if t > OUTRO - 0.6:
                F = (F * (1 - (t - (OUTRO - 0.6)) / 0.6)).astype(np.uint8)
            if m.get("bande"):
                F[:70] = 0
                F[-70:] = 0
            enc.scrivi(F)
            self._avanza()

    def scena(self, enc, frames, sc):
        m = self.mod
        n = int(round(sc["dur"] * FPS))
        # tempo sorgente per ogni fotogramma d'uscita (ralenti = fotogrammi fusi)
        # tempo sorgente (in fotogrammi) e avanzamento del fermo immagine per ogni fotogramma d'uscita
        fermi = sorted(f * FPS for f in sc.get("fermi", []))
        hold = int(0.55 * FPS)
        idx, fq, pos = [], [], 0.0
        while len(idx) < n:
            if fermi and pos >= fermi[0]:
                fermi.pop(0)
                for h in range(hold):
                    idx.append(pos)
                    fq.append(h / hold)
                continue
            idx.append(pos)
            fq.append(None)
            pos += sc["velocita"]
        idx, fq = idx[:n], fq[:n]
        cen = centri(frames, self.info["colore"])
        acc, acc2 = bgr(m["accento"]), bgr(m["accento2"])
        lay = sc["layout"]
        destra = sc["lato"]  # filmato a destra?
        pannelli = []
        if lay == "side":
            forma = sc["forma"]
            bw, bh = {"circle": (440, 440), "diamond": (470, 470), "hexagon": (480, 420), "parallelogram": (540, 400)}.get(forma, (480, 430))
            cx = 950 if destra else 330
            pannelli.append(dict(forma=forma, bw=bw, bh=bh, x=cx - bw / 2, y=360 - bh / 2, zoom=0.92, col=acc, ritardo=0))
            tx, ty, maxw = (330 if destra else 950), 340, 500
        elif lay == "split":
            base = 690 if destra else 50
            pannelli.append(dict(forma="roundrect", bw=260, bh=420, x=base, y=150, zoom=0.92, col=acc, ritardo=0))
            pannelli.append(dict(forma="roundrect", bw=260, bh=420, x=base + 285, y=150, zoom=0.55, col=acc2, ritardo=4))
            tx, ty, maxw = (330 if destra else 950), 340, 500
        elif lay == "split3":
            for j, (z, c) in enumerate([(0.95, acc), (0.65, acc2), (0.42, acc)]):
                pannelli.append(dict(forma="roundrect", bw=380, bh=400, x=40 + j * 410, y=235, zoom=z, col=c, ritardo=j * 5))
            tx, ty, maxw = W / 2, 120, 900
        else:  # full
            pannelli.append(dict(forma="roundrect", bw=1120, bh=540 if m.get("bande") else 560, x=80, y=95 if m.get("bande") else 70,
                                 zoom=0.95, col=acc, ritardo=0, bordo=4))
            tx, ty, maxw = None, None, 0
        for pn in pannelli:
            pn["m"], pn["o"] = maschera(pn["forma"], pn["bw"], pn["bh"], pn.get("bordo", 7))
        # testi
        parola = sc["parola"]
        sotto = sc["sotto"]
        if lay == "full":
            fW = adatta(parola, F_ANTON, 84, 700)
            wl = fW.getbbox(parola)[2]
            x0 = 120 + wl / 2
            el = [(parola, fW, m["testo"], (x0, 560)), ("LINEA", wl, 6, m["accento"], (x0, 612))]
            el.append((sotto, font(F_MONT, 24, "SemiBold"), m["accento2"], (120 + font(F_MONT, 24, "SemiBold").getbbox(sotto)[2] / 2, 640)))
        else:
            fW = adatta(parola, F_ANTON, 92 if lay != "split3" else 80, maxw)
            if fW.size < 66 and " " in parola:  # parola lunga: due righe
                parti = parola.split()
                tagli = [(abs(len(" ".join(parti[:k])) - len(" ".join(parti[k:]))), k) for k in range(1, len(parti))]
                k = min(tagli)[1]
                r1, r2 = " ".join(parti[:k]), " ".join(parti[k:])
                fW = adatta(max(r1, r2, key=len), F_ANTON, 80, maxw)
                wl = max(fW.getbbox(r1)[2], fW.getbbox(r2)[2])
                yy = ty + 30
                el = [(r1, fW, m["testo"], (tx, yy - fW.size * 1.05)), (r2, fW, m["testo"], (tx, yy)),
                      ("LINEA", wl * 0.75, 5, m["accento"], (tx, yy + 55))]
            else:
                wl = fW.getbbox(parola)[2]
                yy = ty
                el = [(parola, fW, m["testo"], (tx, yy)), ("LINEA", wl * 0.75, 5, m["accento"], (tx, yy + 55))]
            el.append((sotto, font(F_MONT, 22, "SemiBold"), m["accento2"], (tx, yy + 82)))
        tl = strato_testo(el)
        dirx = -1 if destra else 1
        for i in range(n):
            t = i / FPS
            F = self.fondo()
            if lay == "full":  # banda scura sotto la parola
                pass
            si = idx[i]
            for pn in pannelli:
                s2 = max(0.0, si - pn["ritardo"] * sc["velocita"])
                a = int(s2)
                b = min(len(frames) - 1, a + 1)
                a = min(a, len(frames) - 1)
                fr = s2 - a
                f = frames[a] if fr < 0.05 or a == b else cv2.addWeighted(frames[a], 1 - fr, frames[b], fr, 0)
                img = ritaglia(f, cen[a], pn["bw"], pn["bh"], pn["zoom"]).astype(np.float32)
                q = fq[i]
                if q is not None:  # fermo immagine: lampo, zoom e colore pieno
                    Mz = cv2.getRotationMatrix2D((pn["bw"] / 2, pn["bh"] / 2), 0, 1 + 0.12 * ease(q))
                    img = cv2.warpAffine(img, Mz, (pn["bw"], pn["bh"]), borderMode=cv2.BORDER_REPLICATE)
                    if q < 0.25:
                        img = img + (255 - img) * (0.7 * (1 - q / 0.25))
                    img = np.clip((img - 128) * 1.15 + 128, 0, 255)
                pe = ease(t / 0.4)
                ox = (1 - pe) * 90 * dirx * (-1)
                incolla(F, img, pn["m"], pn["x"] + ox, pn["y"])
                colimg = np.ones((pn["bh"], pn["bw"], 3), np.float32) * pn["col"]
                incolla(F, colimg, pn["o"], pn["x"] + ox, pn["y"])
            if lay == "full":
                band = F[500:680].astype(np.float32)
                g = np.linspace(0, 0.75, 180)[:, None, None]
                F[500:680] = (band * (1 - g)).astype(np.uint8)
            pe = ease((t - 0.15) / 0.4)
            testo_su(F, tl, dx=(1 - pe) * 60 * dirx, op=pe)
            if m.get("bande"):
                F[:70] = 0
                F[-70:] = 0
            B = self.fondo()
            if m.get("bande"):
                B[:70] = 0
                B[-70:] = 0
            if t < 0.35:
                F = transizione(sc["trans"], F, B, t / 0.35, self.rng)
            elif t > sc["dur"] - 0.2:
                F = transizione("fade", F, B, (sc["dur"] - t) / 0.2, self.rng)
            enc.scrivi(F)
            self._avanza()


# ---------------------------------------------------------------- piano
def piano(src, info, mod, durata):
    contenuto = durata - INTRO - OUTRO
    d0 = SCENA[durata]
    n = max(2, int(round(contenuto / d0)))
    d = contenuto / n
    nr = min(n if mod["ralenti_finali"] >= 99 else mod["ralenti_finali"], n - 1 if mod["ralenti_finali"] < 99 else n)
    vel = [0.5 if i >= n - nr else 1.0 for i in range(n)]
    seg = [(max(0, a), min(src.durata or b, b)) for a, b in info["segmenti"]]
    seg = [(a, b) for a, b in seg if b - a > 0.3]
    if not seg:
        seg = scegli_automatico(src, n, d)
    tot = sum(b - a for a, b in seg)
    need = [d * v for v in vel]
    pezzi = []
    if tot >= sum(need):
        # distribuisci le scene lungo tutto il materiale
        pos = 0.0
        libero = tot - sum(need)
        gap = libero / max(1, n)
        for i in range(n):
            pos += gap / 2
            pezzi.append(_mappa(seg, pos, need[i]))
            pos += need[i] + gap / 2
    else:
        pos = 0.0
        giri = 0
        for i in range(n):
            if giri and vel[i] > 0.5:
                vel[i] = 0.5
                need[i] = d * 0.5
            if pos + need[i] > tot + 1e-6:
                pos, giri = 0.0, giri + 1
                if vel[i] > 0.5:
                    vel[i], need[i] = 0.5, d * 0.5
            pezzi.append(_mappa(seg, pos, need[i]))
            pos += need[i]
    scene = []
    parole = mod["parole"]
    colpo = info["colpo"] or (info["corr"]["titolo"] or "").capitalize() or SPORT
    sotto = colpo[:1].upper() + colpo[1:]
    for i in range(n):
        start, lung = pezzi[i]
        v = vel[i]
        if lung < need[i] - 0.05:  # pezzo corto: rallenta per riempire
            v = max(0.35, lung / d)
        lay = mod["layout"][i % len(mod["layout"])]
        par = parole[i % len(parole)]
        scene.append(dict(start=start, src=d * v, dur=d, velocita=v, layout=lay, lato=(i % 2 == 0),
                          forma=mod["forme"][i % len(mod["forme"])], trans=mod["transizioni"][i % len(mod["transizioni"])],
                          parola=par, sotto=sotto, fermi=[d * v * 0.45] if mod.get("fermo") else []))
    # correzioni indicate da Gianluca sulla clip precedente
    c = info["corr"]
    for T in c["fermi"]:
        k = int((T - INTRO) // d)
        if 0 <= k < n:
            o = (T - INTRO - k * d) * scene[k]["velocita"]
            scene[k]["fermi"] += [max(0, o - 0.35), o, o + 0.35]
    for k, v in c["parole"].items():
        if 1 <= k <= n:
            scene[k - 1]["parola"] = v.upper()
    scene = [x for i, x in enumerate(scene, 1) if i not in c["togli"]] or scene
    if len(scene) != n:
        d2 = contenuto / len(scene)
        for x in scene:
            x["src"] = d2 * x["velocita"] + (0.55 * len(x["fermi"]))
            x["dur"] = d2
    return scene


def _mappa(seg, pos, need):
    """Posizione nel materiale concatenato -> (inizio, lunghezza) dentro un unico pezzo."""
    acc = 0.0
    for a, b in seg:
        L = b - a
        if pos < acc + L:
            off = pos - acc
            if off + need > L:
                off = max(0.0, L - need)
            return a + off, min(need, L)
        acc += L
    a, b = seg[-1]
    return max(a, b - need), min(need, b - a)


# ---------------------------------------------------------------- main
def monta(video, descrizione, durata, modello, out, brano=None, sport=None):
    global SPORT
    SPORT = "Tennis" if str(sport or "").strip().lower().startswith("tennis") else "Padel"
    mod = MODELLI.get(modello, MODELLI["spot"])
    durata = leggi_durata(durata)
    info = leggi_descrizione(descrizione)
    src = Sorgente(video)
    sc = piano(src, info, mod, durata)
    mt = Montatore(mod, info, None)
    tmp = tempfile.mkdtemp()
    parti = []
    e = Encoder(os.path.join(tmp, "s00.mp4"))
    mt.intro(e)
    e.chiudi()
    parti.append("s00.mp4")
    tagli = [INTRO]
    t = INTRO
    for i, s in enumerate(sc, 1):
        frames = src.leggi(s["start"], s["src"] + 0.2)
        nm = "s%02d.mp4" % i
        e = Encoder(os.path.join(tmp, nm))
        mt.scena(e, frames, s)
        e.chiudi()
        parti.append(nm)
        del frames
        t += s["dur"]
        tagli.append(t)
        print("scena %d/%d fatta" % (i, len(sc)), flush=True)
    e = Encoder(os.path.join(tmp, "s99.mp4"))
    mt.outro(e)
    e.chiudi()
    parti.append("s99.mp4")
    with open(os.path.join(tmp, "lista.txt"), "w") as f:
        f.writelines("file '%s'\n" % p for p in parti)
    vid = os.path.join(tmp, "video.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "lista.txt"), "-c", "copy", vid], check=True)
    tot = t + OUTRO
    if brano:
        af = ["-i", brano, "-filter_complex",
              f"[1:a]atrim=0:{tot},asetpts=N/SR/TB,afade=t=in:d=0.3,afade=t=out:st={tot - 1.5}:d=1.5[a]", "-map", "0:v", "-map", "[a]"]
    else:
        wav = os.path.join(tmp, "musica.wav")
        musica.genera(mod["musica"], mod["bpm"], tot, tagli, mod["tonica"], wav)
        af = ["-i", wav, "-map", "0:v", "-map", "1:a"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid] + af +
                   ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    return dict(durata=tot, scene=len(sc), info=info)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--descrizione", default="")
    ap.add_argument("--durata", default="30")
    ap.add_argument("--modello", default="spot")
    ap.add_argument("--musica", default=None)
    ap.add_argument("--out", default="clip.mp4")
    ap.add_argument("--sport", default="Padel")
    a = ap.parse_args()
    r = monta(a.video, a.descrizione, a.durata, a.modello, a.out, a.musica, a.sport)
    print("FATTO", r)
