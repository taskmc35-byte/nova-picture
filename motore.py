"""Nova Picture — motore volti (gira sul computer del fotografo).

Rilevamento: YuNet (OpenCV Zoo, MIT/Apache 2.0)
Riconoscimento: AuraFace glintr100 (Apache 2.0, uso commerciale permesso)
Nessuna immagine di volto lascia il computer: si salva solo il codice numerico (512 valori).
"""
import os
import sys
import numpy as np
import cv2

RAW_EXT = {".arw", ".cr2", ".cr3", ".nef", ".nrw", ".raf", ".dng", ".orf", ".rw2", ".pef", ".srw"}
IMG_EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".webp"} | RAW_EXT

# soglie validate sul test ELC (430 foto, 3 fotografi)
MIN_LATO_VOLTO = 60      # px, su immagine ridotta a 1600 px
MIN_CONF = 0.90
MIN_LUCE = 55            # volti più bui non vengono indicizzati
MIN_NITIDEZZA = 25       # volti mossi non vengono indicizzati

# modello ArcFace: posizione dei 5 punti (occhi, naso, bocca) nel ritaglio 112x112
_ARC = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                 [41.5493, 92.3655], [70.7299, 92.2041]], np.float32)


def cartella_modelli():
    """Modelli piccoli, inclusi nell'app."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "modelli")


def cartella_dati():
    """Cartella scrivibile dell'utente (l'app installata non può scrivere dentro sé stessa)."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
        d = os.path.join(base, "Nova Picture")
    elif sys.platform == "darwin":
        d = os.path.expanduser("~/Library/Application Support/Nova Picture")
    else:
        d = os.path.expanduser("~/.novapicture")
    os.makedirs(d, exist_ok=True)
    return d


def percorso_riconoscimento():
    """Il modello AuraFace (260 MB) sta nella cartella dell'app se c'è, altrimenti viene scaricato nella cartella utente."""
    locale = os.path.join(cartella_modelli(), "glintr100.onnx")
    return locale if os.path.exists(locale) else os.path.join(cartella_dati(), "glintr100.onnx")


MODELLO_URL = "https://huggingface.co/fal/AuraFace-v1/resolve/main/glintr100.onnx"


def assicura_modelli(avanzamento=None):
    """Al primo avvio scarica il modello di riconoscimento AuraFace (260 MB, Apache 2.0)."""
    dest = percorso_riconoscimento()
    if os.path.exists(dest) and os.path.getsize(dest) > 200_000_000:
        return dest
    import httpx
    tmp = dest + ".parziale"
    with httpx.stream("GET", MODELLO_URL, follow_redirects=True, timeout=60) as r:
        r.raise_for_status()
        tot, fatto = int(r.headers.get("content-length", 0)), 0
        with open(tmp, "wb") as f:
            for blocco in r.iter_bytes(1 << 20):
                f.write(blocco)
                fatto += len(blocco)
                if avanzamento:
                    avanzamento(fatto, tot)
    os.replace(tmp, dest)
    return dest


class Motore:
    def __init__(self):
        import onnxruntime as ort
        m = cartella_modelli()
        self.det = cv2.FaceDetectorYN.create(os.path.join(m, "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.6, 0.3, 5000)
        self.persone_viste = 0
        prov = [p for p in ("CoreMLExecutionProvider", "DmlExecutionProvider", "CUDAExecutionProvider") if p in ort.get_available_providers()]
        self.rec = ort.InferenceSession(percorso_riconoscimento(), providers=prov + ["CPUExecutionProvider"])
        self.inp = self.rec.get_inputs()[0].name
        self._seg = None

    def quota_persona(self, img):
        """Frazione dell'immagine occupata da persone (corpo, capelli, vestiti), anche senza volto visibile.
        Modello MediaPipe selfie multiclass (Apache 2.0)."""
        import mediapipe as mp
        if self._seg is None:
            from mediapipe.tasks import python as mpt
            from mediapipe.tasks.python import vision
            opt = vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=os.path.join(cartella_modelli(), "selfie_multiclass_256x256.tflite")),
                                               output_confidence_masks=True)
            self._seg = vision.ImageSegmenter.create_from_options(opt)
        small = cv2.cvtColor(self.riduci(img, 512), cv2.COLOR_BGR2RGB)
        r = self._seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(small)))
        sfondo = r.confidence_masks[0].numpy_view()[..., 0]
        return float((sfondo < 0.5).mean())

    # ---------- lettura immagini ----------
    @staticmethod
    def leggi(percorso):
        """Restituisce l'immagine BGR orientata correttamente (per i RAW usa l'anteprima incorporata)."""
        ext = os.path.splitext(percorso)[1].lower()
        if ext in RAW_EXT:
            import rawpy
            with rawpy.imread(percorso) as raw:
                flip = raw.sizes.flip
                sensore_orizz = raw.sizes.width >= raw.sizes.height
                th = raw.extract_thumb()
                if th.format == rawpy.ThumbFormat.JPEG:
                    img = cv2.imdecode(np.frombuffer(th.data, np.uint8), cv2.IMREAD_COLOR)
                else:
                    img = cv2.cvtColor(th.data, cv2.COLOR_RGB2BGR)
            # alcune anteprime sono già raddrizzate (es. riscritte da Lightroom): in quel caso non ruotare
            if flip in (5, 6) and (img.shape[1] >= img.shape[0]) != sensore_orizz:
                flip = 0
            if flip == 3:
                img = cv2.rotate(img, cv2.ROTATE_180)
            elif flip == 5:
                img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
            elif flip == 6:
                img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
            return img
        data = np.fromfile(percorso, np.uint8)  # funziona anche con percorsi con accenti su Windows
        return cv2.imdecode(data, cv2.IMREAD_COLOR)  # applica già l'orientamento EXIF

    @staticmethod
    def riduci(img, lato):
        s = lato / max(img.shape[:2])
        return cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else img

    # ---------- volti ----------
    @staticmethod
    def _allinea(img, f):
        pts = f[4:14].reshape(5, 2).astype(np.float32)
        M, _ = cv2.estimateAffinePartial2D(pts, _ARC, method=cv2.LMEDS)
        return cv2.warpAffine(img, M, (112, 112), borderValue=0)

    @staticmethod
    def _qualita(al):
        g = cv2.cvtColor(al, cv2.COLOR_BGR2GRAY).astype(np.float32)
        luce = float(g[30:90, 25:87].mean())
        nit = float(cv2.Laplacian(g[20:100, 15:97], cv2.CV_32F).var())
        return luce, nit

    def volti(self, img):
        """Trova i volti utilizzabili. Ritorna lista di dict: codice (512), box normalizzato, qualità.
        In self.persone_viste resta quante persone sono state viste in tutto (anche volti piccoli, bui o mossi)."""
        im = self.riduci(img, 1600)
        h, w = im.shape[:2]
        self.det.setInputSize((w, h))
        _, ff = self.det.detect(im)
        # conteggio prudente: qualunque volto plausibile, anche piccolo, rende la foto NON pubblica in automatico
        self.persone_viste = 0 if ff is None else int(sum(1 for f in ff if f[14] >= 0.6 and f[2] >= 16))
        out, crops = [], []
        for f in ([] if ff is None else ff):
            if f[2] < MIN_LATO_VOLTO or f[14] < MIN_CONF:
                continue
            al = self._allinea(im, f)
            luce, nit = self._qualita(al)
            if luce < MIN_LUCE or nit < MIN_NITIDEZZA:
                continue
            crops.append(al)
            out.append({"box": [float(f[0] / w), float(f[1] / h), float(f[2] / w), float(f[3] / h)],
                        "qualita": round(min(1.0, nit / 200.0) * float(f[14]), 3)})
        if crops:
            x = ((np.array(crops)[..., ::-1].astype(np.float32) - 127.5) / 127.5).transpose(0, 3, 1, 2)
            E = self.rec.run(None, {self.inp: x})[0]
            E /= np.linalg.norm(E, axis=1, keepdims=True)
            for d, e in zip(out, E):
                d["codice"] = e.astype(np.float32)
        return out

    def codice_selfie(self, img):
        """Codice del volto più grande (usato per i test: nel prodotto il selfie si calcola nel telefono)."""
        v = self.volti(img)
        return max(v, key=lambda d: d["box"][2])["codice"] if v else None


def jpeg(img, lato, qualita):
    ok, buf = cv2.imencode(".jpg", Motore.riduci(img, lato), [cv2.IMWRITE_JPEG_QUALITY, qualita, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
    return buf.tobytes()
