"""I modelli di stile delle videoclip."""

# Testi del modello Ralenti, usati da tutti i modelli
PAROLE = ["TECNICA", "GESTO", "IMPATTO", "PRECISIONE", "EQUILIBRIO", "CONTROLLO", "TIMING", "FLUIDITÀ"]

MODELLI = {
    "spot": dict(
        nome="Spot",
        bg=("#1f2b45", "#0d1424"), linee=("#b8a27e", 0.08),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["side", "side", "side", "split", "side", "side", "side", "side"],
        forme=["roundrect", "circle", "hexagon", "diamond"],
        transizioni=["zoom", "iris", "diag", "glitch", "blinds", "hex"],
        parole=PAROLE, musica="edm", bpm=124, tonica=57, ralenti_finali=2,
    ),
    "cinema": dict(
        nome="Cinema",
        bg=("#192338", "#05080f"), linee=("#b8a27e", 0.0),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["full"], forme=["roundrect"],
        transizioni=["fade", "zoom", "diag", "fade"],
        parole=PAROLE,
        musica="cinematic", bpm=96, tonica=50, ralenti_finali=1, bande=True,
    ),
    "glitch": dict(
        nome="Glitch",
        bg=("#192338", "#070b14"), linee=("#ffffff", 0.06),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["side", "side", "split", "side"],
        forme=["parallelogram", "roundrect", "diamond"],
        transizioni=["glitch", "blinds", "glitch", "zoom"],
        parole=PAROLE,
        musica="glitch", bpm=128, tonica=52, ralenti_finali=1,
    ),
    "ralenti": dict(
        nome="Ralenti",
        bg=("#22304d", "#0b1120"), linee=("#b8a27e", 0.06),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["side", "full", "side"], forme=["circle", "hexagon", "roundrect"],
        transizioni=["iris", "fade", "hex"],
        parole=PAROLE,
        musica="chill", bpm=90, tonica=55, ralenti_finali=99, fermo=True,
    ),
    "schermo": dict(
        nome="Schermo diviso",
        bg=("#192338", "#0a101d"), linee=("#b8a27e", 0.08),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["split", "split3", "split"], forme=["roundrect"],
        transizioni=["diag", "blinds", "iris", "zoom"],
        parole=PAROLE,
        musica="groove", bpm=118, tonica=53, ralenti_finali=1,
    ),
}
