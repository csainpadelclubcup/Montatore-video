"""I modelli di stile delle videoclip."""

PAROLE_SPOT = ["TECNICA", "POSIZIONE", "CONTROLLO", "PRECISIONE", "EQUILIBRIO", "RITMO", "POTENZA", "GRINTA", "IMPATTO", "PASSIONE"]

MODELLI = {
    "spot": dict(
        nome="Spot",
        bg=("#1f2b45", "#0d1424"), linee=("#b8a27e", 0.08),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["side", "side", "side", "split", "side", "side", "side", "side"],
        forme=["roundrect", "circle", "hexagon", "diamond"],
        transizioni=["zoom", "iris", "diag", "glitch", "blinds", "hex"],
        parole=PAROLE_SPOT, musica="edm", bpm=124, tonica=57, ralenti_finali=2,
    ),
    "cinema": dict(
        nome="Cinema",
        bg=("#192338", "#05080f"), linee=("#b8a27e", 0.0),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["full"], forme=["roundrect"],
        transizioni=["fade", "zoom", "diag", "fade"],
        parole=["TECNICA", "STILE", "CLASSE", "CONTROLLO", "TALENTO", "PRECISIONE", "ELEGANZA", "IMPATTO"],
        musica="cinematic", bpm=96, tonica=50, ralenti_finali=1, bande=True,
    ),
    "glitch": dict(
        nome="Glitch",
        bg=("#192338", "#070b14"), linee=("#ffffff", 0.06),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["side", "side", "split", "side"],
        forme=["parallelogram", "roundrect", "diamond"],
        transizioni=["glitch", "blinds", "glitch", "zoom"],
        parole=["ENERGIA", "POTENZA", "VELOCITÀ", "GRINTA", "RITMO", "ATTACCO", "RIFLESSI", "IMPATTO"],
        musica="glitch", bpm=128, tonica=52, ralenti_finali=1,
    ),
    "ralenti": dict(
        nome="Ralenti",
        bg=("#22304d", "#0b1120"), linee=("#b8a27e", 0.06),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["side", "full", "side"], forme=["circle", "hexagon", "roundrect"],
        transizioni=["iris", "fade", "hex"],
        parole=["TECNICA", "GESTO", "IMPATTO", "PRECISIONE", "EQUILIBRIO", "CONTROLLO", "TIMING", "FLUIDITÀ"],
        musica="chill", bpm=90, tonica=55, ralenti_finali=99, fermo=True,
    ),
    "schermo": dict(
        nome="Schermo diviso",
        bg=("#192338", "#0a101d"), linee=("#b8a27e", 0.08),
        accento="#b8a27e", accento2="#ffffff", testo="#ffffff",
        layout=["split", "split3", "split"], forme=["roundrect"],
        transizioni=["diag", "blinds", "iris", "zoom"],
        parole=["TECNICA", "SQUADRA", "RITMO", "PRECISIONE", "GRINTA", "PASSIONE", "CONTROLLO", "POTENZA"],
        musica="groove", bpm=118, tonica=53, ralenti_finali=1,
    ),
}
