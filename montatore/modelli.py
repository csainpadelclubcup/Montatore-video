"""I modelli di stile delle videoclip."""

PAROLE_SPOT = ["TECNICA", "POSIZIONE", "CONTROLLO", "PRECISIONE", "EQUILIBRIO", "RITMO", "POTENZA", "GRINTA", "IMPATTO", "PASSIONE"]

MODELLI = {
    "spot": dict(
        nome="Spot",
        bg=("#121d45", "#060b1f"), linee=("#14b8a6", 0.10),
        accento="#f47b20", accento2="#14b8a6", testo="#ffffff",
        layout=["side", "side", "side", "split", "side", "side", "side", "side"],
        forme=["roundrect", "circle", "hexagon", "diamond"],
        transizioni=["zoom", "iris", "diag", "glitch", "blinds", "hex"],
        parole=PAROLE_SPOT, musica="edm", bpm=124, tonica=57, ralenti_finali=2,
    ),
    "cinema": dict(
        nome="Cinema",
        bg=("#141416", "#000000"), linee=("#d4a72c", 0.0),
        accento="#d4a72c", accento2="#e8e1cf", testo="#ffffff",
        layout=["full"], forme=["roundrect"],
        transizioni=["fade", "zoom", "diag", "fade"],
        parole=["TECNICA", "STILE", "CLASSE", "CONTROLLO", "TALENTO", "PRECISIONE", "ELEGANZA", "IMPATTO"],
        musica="cinematic", bpm=96, tonica=50, ralenti_finali=1, bande=True,
    ),
    "glitch": dict(
        nome="Glitch",
        bg=("#1d0730", "#05010a"), linee=("#ff2bd6", 0.12),
        accento="#ff2bd6", accento2="#00e5ff", testo="#ffffff",
        layout=["side", "side", "split", "side"],
        forme=["parallelogram", "roundrect", "diamond"],
        transizioni=["glitch", "blinds", "glitch", "zoom"],
        parole=["ENERGIA", "POTENZA", "VELOCITÀ", "GRINTA", "RITMO", "ATTACCO", "RIFLESSI", "IMPATTO"],
        musica="glitch", bpm=128, tonica=52, ralenti_finali=1,
    ),
    "ralenti": dict(
        nome="Ralenti",
        bg=("#0c3236", "#021012"), linee=("#2ee6c5", 0.08),
        accento="#ffffff", accento2="#2ee6c5", testo="#ffffff",
        layout=["side", "full", "side"], forme=["circle", "hexagon", "roundrect"],
        transizioni=["iris", "fade", "hex"],
        parole=["TECNICA", "GESTO", "IMPATTO", "PRECISIONE", "EQUILIBRIO", "CONTROLLO", "TIMING", "FLUIDITÀ"],
        musica="chill", bpm=90, tonica=55, ralenti_finali=99, fermo=True,
    ),
    "schermo": dict(
        nome="Schermo diviso",
        bg=("#111c30", "#060a14"), linee=("#3b82f6", 0.10),
        accento="#f47b20", accento2="#60a5fa", testo="#ffffff",
        layout=["split", "split3", "split"], forme=["roundrect"],
        transizioni=["diag", "blinds", "iris", "zoom"],
        parole=["TECNICA", "SQUADRA", "RITMO", "PRECISIONE", "GRINTA", "PASSIONE", "CONTROLLO", "POTENZA"],
        musica="groove", bpm=118, tonica=53, ralenti_finali=1,
    ),
}
