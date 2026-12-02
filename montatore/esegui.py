"""Eseguito da GitHub Actions: scarica da Drive, monta, carica su Drive, aggiorna il foglio.

I dati arrivano nel payload dell'evento (letto da file, mai stampato nei log).
"""
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modelli import MODELLI  # noqa: E402
from monta import monta  # noqa: E402

with open(os.environ["GITHUB_EVENT_PATH"]) as f:
    _ev = json.load(f)["client_payload"]
TK = _ev["tk"]
P = _ev["d"]


def req(url, data=None, method=None, headers=None):
    h = {"Authorization": "Bearer " + TK}
    h.update(headers or {})
    return urllib.request.Request(url, data=data, method=method, headers=h)


def scarica(fid, path):
    url = "https://www.googleapis.com/drive/v3/files/%s?alt=media&supportsAllDrives=true" % fid
    with urllib.request.urlopen(req(url), timeout=600) as r, open(path, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)


def carica(path, nome, cartella, descrizione):
    meta = json.dumps({"name": nome, "parents": [cartella], "description": descrizione}).encode()
    r = urllib.request.urlopen(req(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&supportsAllDrives=true",
        data=meta, method="POST",
        headers={"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4"}))
    loc = r.headers["Location"]
    with open(path, "rb") as f:
        dati = f.read()
    r = urllib.request.urlopen(req(loc, data=dati, method="PUT", headers={"Content-Type": "video/mp4"}), timeout=600)
    return json.load(r)["id"]


def cestina_uguali(nome, cartella, riga, modello):
    """Una sola versione: cestina le clip con lo stesso nome o della stessa richiesta e modello."""
    q = urllib.parse.quote("'%s' in parents and trashed = false" % cartella)
    try:
        r = json.load(urllib.request.urlopen(req("https://www.googleapis.com/drive/v3/files?q=" + q +
                                                 "&fields=files(id,name,description)&pageSize=200&supportsAllDrives=true&includeItemsFromAllDrives=true")))
        for f in r.get("files", []):
            try:
                meta = json.loads(f.get("description") or "{}")
            except ValueError:
                meta = {}
            if f["name"] == nome or (riga and meta.get("riga") == riga and meta.get("modello") == modello):
                urllib.request.urlopen(req("https://www.googleapis.com/drive/v3/files/%s?supportsAllDrives=true" % f["id"],
                                           data=b'{"trashed": true}', method="PATCH", headers={"Content-Type": "application/json"}))
    except Exception as e:
        print("Pulizia non riuscita:", e)


def anteprima(path, m):
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", "fps=1/2,scale=320:-1,tile=4x4", "-frames:v", "1",
                    "anteprime/%s.jpg" % m])


def foglio(valori):
    if not P.get("foglio"):
        return
    url = "https://sheets.googleapis.com/v4/spreadsheets/%s/values/%s?valueInputOption=USER_ENTERED" % (
        P["foglio"], urllib.parse.quote(P["intervallo"]))
    body = json.dumps({"values": [valori]}).encode()
    try:
        urllib.request.urlopen(req(url, data=body, method="PUT", headers={"Content-Type": "application/json"}))
    except Exception as e:  # il foglio non deve bloccare il lavoro
        print("Foglio non aggiornato:", e)


def main():
    os.makedirs("lavoro", exist_ok=True)
    os.makedirs("anteprime", exist_ok=True)
    video = "lavoro/sorgente"
    print("Scarico il video...", flush=True)
    scarica(P["video"], video)
    brano = None
    if P.get("musica"):
        brano = "lavoro/musica"
        scarica(P["musica"], brano)
    mod = (P.get("modello") or "spot").lower()
    if "tutti" in mod or "all" in mod:
        lista = list(MODELLI)
    else:
        lista = [next((k for k, v in MODELLI.items() if k in mod or v["nome"].lower() in mod), "spot")]
    nome_base = P.get("nome_file") or "Clip"
    link = []
    for m in lista:
        out = "lavoro/%s.mp4" % m
        print("Monto modello", m, flush=True)
        r = monta(video, P.get("descrizione", ""), P.get("durata", "30"), m, out, brano, P.get("sport"))
        nome = "%s - %s.mp4" % (nome_base, MODELLI[m]["nome"])
        meta = json.dumps({"riga": P.get("riga"), "modello": m, "titolo": P.get("titolo", nome_base), "sport": P.get("sport", "Padel")})
        cestina_uguali(nome, P["cartella"], P.get("riga"), m)
        fid = carica(out, nome, P["cartella"], meta)
        anteprima(out, m)
        link.append("https://drive.google.com/file/d/%s/view" % fid)
        print("Caricato", nome, "(%.0f s, %d scene)" % (r["durata"], r["scene"]), flush=True)
    print("FINE", len(link), "clip")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        raise
