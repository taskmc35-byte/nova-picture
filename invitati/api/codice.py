"""Nova Picture – codice del volto dal selfie dell'invitato.

Riceve un JPEG, trova il volto, ne ricava il codice numerico (512 valori) e lo restituisce.
Il selfie resta solo in memoria per la durata della richiesta: non viene salvato da nessuna parte.
Stessi modelli e stessa preparazione del programma desktop, così i codici sono confrontabili.
"""
import json
import os
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler

import cv2
import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
YUNET = os.path.join(QUI, "..", "modelli", "face_detection_yunet_2023mar.onnx")
MODELLO_URL = "https://huggingface.co/fal/AuraFace-v1/resolve/main/glintr100.onnx"  # Apache 2.0
MODELLO = "/tmp/glintr100.onnx"
MAX_BYTE = 4_000_000

_ARC = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                 [41.5493, 92.3655], [70.7299, 92.2041]], np.float32)

_lock = threading.Lock()
_rec = None


def _riconoscimento():
    """Il modello (260 MB) si scarica al primo avvio dell'istanza e resta in memoria per le richieste successive."""
    global _rec
    with _lock:
        if _rec is None:
            if not (os.path.exists(MODELLO) and os.path.getsize(MODELLO) > 200_000_000):
                tmp = MODELLO + ".parziale"
                with urllib.request.urlopen(MODELLO_URL, timeout=60) as r, open(tmp, "wb") as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b:
                            break
                        f.write(b)
                os.replace(tmp, MODELLO)
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.intra_op_num_threads = 2
            _rec = ort.InferenceSession(MODELLO, so, providers=["CPUExecutionProvider"])
    return _rec


def codice(dati):
    img = cv2.imdecode(np.frombuffer(dati, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return {"errore": "immagine"}
    s = 1280 / max(img.shape[:2])
    if s < 1:
        img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = img.shape[:2]
    det = cv2.FaceDetectorYN.create(YUNET, "", (w, h), 0.7, 0.3, 50)
    _, ff = det.detect(img)
    if ff is None or len(ff) == 0:
        return {"errore": "nessun_volto"}
    f = max(ff, key=lambda r: r[2] * r[3])
    if f[2] < 50:
        return {"errore": "troppo_lontano"}
    pts = f[4:14].reshape(5, 2).astype(np.float32)
    M, _ = cv2.estimateAffinePartial2D(pts, _ARC, method=cv2.LMEDS)
    al = cv2.warpAffine(img, M, (112, 112), borderValue=0)
    g = cv2.cvtColor(al, cv2.COLOR_BGR2GRAY).astype(np.float32)
    if float(g[30:90, 25:87].mean()) < 45:
        return {"errore": "poca_luce"}
    if float(cv2.Laplacian(g[20:100, 15:97], cv2.CV_32F).var()) < 15:
        return {"errore": "mosso"}
    x = ((al[None, ..., ::-1].astype(np.float32) - 127.5) / 127.5).transpose(0, 3, 1, 2)
    rec = _riconoscimento()
    e = rec.run(None, {rec.get_inputs()[0].name: x})[0][0]
    e = e / np.linalg.norm(e)
    return {"codice": [round(float(v), 6) for v in e]}


class handler(BaseHTTPRequestHandler):
    def _rispondi(self, stato, corpo):
        b = json.dumps(corpo).encode()
        self.send_response(stato)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BYTE:
                return self._rispondi(413, {"errore": "dimensione"})
            dati = self.rfile.read(n)
            r = codice(dati)
            del dati
            self._rispondi(200 if "codice" in r else 422, r)
        except Exception as ex:  # noqa: BLE001
            print("errore codice:", repr(ex))
            self._rispondi(500, {"errore": "server"})

    def do_GET(self):
        # riscaldamento: la pagina lo chiama all'apertura così il modello è pronto quando arriva il selfie
        try:
            _riconoscimento()
            self._rispondi(200, {"pronto": True})
        except Exception as ex:  # noqa: BLE001
            print("errore preparazione:", repr(ex))
            self._rispondi(500, {"pronto": False})
