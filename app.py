"""Nova Picture — programma desktop per il fotografo (Windows e Mac).

Avvio:  python app.py
"""
import os
import sys
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QSize, QRectF, QPointF, QByteArray, QTimer, QMimeData
from PySide6.QtGui import (QPainter, QColor, QRadialGradient, QConicalGradient, QPen, QPixmap, QIcon, QFont,
                           QFontDatabase, QPainterPath, QImage, QBrush, QAction, QDrag)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QWidget, QMainWindow, QFrame, QLabel, QPushButton, QLineEdit, QVBoxLayout,
                               QHBoxLayout, QGridLayout, QStackedWidget, QListWidget, QListWidgetItem, QListView,
                               QFileDialog, QMessageBox, QAbstractButton, QSizePolicy, QButtonGroup, QComboBox,
                               QDialog, QProgressBar, QScrollArea, QMenu, QGraphicsDropShadowEffect, QInputDialog)

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
from motore import cartella_dati
CACHE = Path(cartella_dati()) / "cache"

# ---------------- identità visiva (direzione E · Vetro notturno) ----------------
BG, TX, MU = "#05070F", "#EEF2FF", "#9AA6C4"
BL, VI, CY, OR = "#4D8DFF", "#8B5CFF", "#3BE7FF", "#FF8A3D"

QSS = f"""
* {{ font-family: 'Inter'; color: {TX}; }}
QWidget#radice {{ background: transparent; }}
QFrame#card {{ background: rgba(22,30,56,150); border: 1px solid rgba(130,160,255,45); border-radius: 20px; }}
QLabel#titolo {{ font-family: 'Sora'; font-size: 30px; font-weight: 600; }}
QLabel#h2 {{ font-family: 'Sora'; font-size: 16px; font-weight: 600; }}
QLabel#muto {{ color: {MU}; font-size: 13px; }}
QLabel#numero {{ font-family: 'Sora'; font-size: 20px; font-weight: 600; }}
QPushButton {{ border-radius: 22px; padding: 0 20px; min-height: 44px; font-size: 14px; font-weight: 500; }}
QPushButton#primario {{ color: white; font-weight: 600; border: 0;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {BL}, stop:1 {VI}); }}
QPushButton#primario:hover {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6A9FFF, stop:1 #9D74FF); }}
QPushButton#primario:disabled {{ background: rgba(130,160,255,40); color: {MU}; }}
QPushButton#secondario {{ background: rgba(255,255,255,10); border: 1px solid rgba(130,160,255,60); }}
QPushButton#secondario:hover {{ background: rgba(77,141,255,40); }}
QPushButton#tab {{ min-height: 32px; border-radius: 16px; padding: 0 14px; font-size: 13px; color: {MU}; background: transparent; border: 1px solid transparent; }}
QPushButton#tab:checked {{ color: #CFE0FF; background: rgba(77,141,255,46); border: 1px solid rgba(77,141,255,140); }}
QPushButton#rail {{ min-height: 48px; min-width: 48px; max-width: 48px; border-radius: 14px; padding: 0; background: transparent; border: 1px solid transparent; }}
QPushButton#rail:checked {{ background: rgba(77,141,255,40); border: 1px solid rgba(77,141,255,115); }}
QPushButton#rail:hover {{ background: rgba(255,255,255,12); }}
QLineEdit, QComboBox {{ background: rgba(255,255,255,10); border: 1px solid rgba(130,160,255,60); border-radius: 12px;
    padding: 0 14px; min-height: 44px; font-size: 14px; selection-background-color: {BL}; }}
QLineEdit:focus {{ border: 1px solid {BL}; }}
QComboBox QAbstractItemView {{ background: #0E1430; border: 1px solid rgba(130,160,255,60); selection-background-color: rgba(77,141,255,80); }}
QListWidget {{ background: transparent; border: 0; outline: 0; }}
QListWidget::item {{ border-radius: 14px; }}
QListWidget::item:selected {{ background: rgba(77,141,255,40); }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px; }}
QScrollBar::handle:vertical {{ background: rgba(130,160,255,70); border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QMenu {{ background: #0E1430; border: 1px solid rgba(130,160,255,60); border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 8px 16px; border-radius: 6px; }}
QMenu::item:selected {{ background: rgba(77,141,255,60); }}
QToolTip {{ background: #0E1430; color: {TX}; border: 1px solid rgba(130,160,255,60); }}
QDialog {{ background: #0A0F22; }}
"""

ICONE = {
    "eventi": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18"/>',
    "foto": '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
    "esci": '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 17l5-5-5-5M15 12H3"/>',
    "carica": '<path d="M12 16V4m0 0-5 5m5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
    "occhio": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    "piu": '<path d="M12 5v14M5 12h14"/>',
    "stampa": '<path d="M12 4v12m0 0 5-5m-5 5-5-5M4 20h16"/>',
    "griglia": '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
    "album": '<path d="M4 7a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2Z"/>',
    "sinistra": '<path d="M15 5l-7 7 7 7"/>',
    "destra": '<path d="M9 5l7 7-7 7"/>',
    "chiudi": '<path d="M6 6l12 12M18 6 6 18"/>',
    "logo": None,
}


def icona(nome, colore=MU, lato=22):
    if nome == "logo":
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28"><rect x="2" y="6" width="24" height="18" rx="5" fill="none" stroke="#7FB0FF" stroke-width="2"/><circle cx="14" cy="15" r="4.5" fill="#7FB0FF"/><rect x="9" y="3" width="10" height="4" rx="1.5" fill="#7FB0FF"/></svg>'
    else:
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{colore}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONE[nome]}</svg>'
    r = QSvgRenderer(QByteArray(svg.encode()))
    pm = QPixmap(lato * 2, lato * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    r.render(p)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


def alone(widget, colore=BL, raggio=28, alfa=140):
    e = QGraphicsDropShadowEffect(widget)
    c = QColor(colore)
    c.setAlpha(alfa)
    e.setColor(c)
    e.setBlurRadius(raggio)
    e.setOffset(0, 0)
    widget.setGraphicsEffect(e)


# ---------------- componenti grafici ----------------
class Sfondo(QWidget):
    """Fondo blu notte con luci ambientali (blu in alto a destra, arancio in basso, viola a sinistra)."""
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(BG))
        w, h = self.width(), self.height()
        for cx, cy, r, col, a in [(w - 40, -80, 700, "#3D6EFF", 150), (w - 20, h + 60, 720, "#FF7A30", 130), (w * 0.3, h + 160, 600, "#8B5CFF", 80)]:
            g = QRadialGradient(QPointF(cx, cy), r)
            c = QColor(col)
            c.setAlpha(a)
            g.setColorAt(0, c)
            c.setAlpha(0)
            g.setColorAt(1, c)
            p.fillRect(self.rect(), QBrush(g))


def card():
    f = QFrame()
    f.setObjectName("card")
    return f


def etichetta(testo, nome=None, wrap=False):
    l = QLabel(testo)
    if nome:
        l.setObjectName(nome)
    l.setWordWrap(wrap)
    return l


class Anello(QWidget):
    def __init__(self, lato=132):
        super().__init__()
        self.setFixedSize(lato, lato)
        self.valore, self.testo, self.sotto = 0.0, "0%", ""

    def imposta(self, valore, testo, sotto):
        self.valore, self.testo, self.sotto = max(0.0, min(1.0, valore)), testo, sotto
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(9, 9, self.width() - 18, self.height() - 18)
        p.setPen(QPen(QColor(130, 160, 255, 40), 9))
        p.drawEllipse(r)
        if self.valore > 0:
            g = QConicalGradient(r.center(), 90)
            g.setColorAt(0, QColor(BL)); g.setColorAt(0.45, QColor(VI)); g.setColorAt(0.9, QColor(CY)); g.setColorAt(1, QColor(BL))
            glow = QPen(QColor(77, 141, 255, 60), 16, Qt.SolidLine, Qt.RoundCap)
            p.setPen(glow)
            p.drawArc(r, 90 * 16, int(-self.valore * 360 * 16))
            p.setPen(QPen(QBrush(g), 9, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(r, 90 * 16, int(-self.valore * 360 * 16))
        p.setPen(QColor(TX))
        f = QFont("Sora", 22, QFont.DemiBold)
        p.setFont(f)
        p.drawText(QRectF(0, self.height() / 2 - 26, self.width(), 34), Qt.AlignCenter, self.testo)
        p.setPen(QColor(MU))
        p.setFont(QFont("Inter", 10))
        p.drawText(QRectF(0, self.height() / 2 + 8, self.width(), 20), Qt.AlignCenter, self.sotto)


class Interruttore(QAbstractButton):
    def __init__(self, acceso=True):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(acceso)
        self.setFixedSize(44, 26)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, 42, 24)
        if self.isChecked():
            from PySide6.QtGui import QLinearGradient
            g = QLinearGradient(r.topLeft(), r.topRight())
            g.setColorAt(0, QColor(BL)); g.setColorAt(1, QColor(VI))
            p.setBrush(g)
        else:
            p.setBrush(QColor(130, 160, 255, 50))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(r, 12, 12)
        p.setBrush(QColor("#FFFFFF"))
        x = 21 if self.isChecked() else 4
        p.drawEllipse(QRectF(x, 4, 18, 18))


def misura(b):
    if b >= 1024 ** 3:
        return f"{b / 1024 ** 3:.1f} GB".replace(".", ",")
    return f"{b / 1024 ** 2:.0f} MB"


class SpazioArchivio(QWidget):
    """Spazio usato su Supabase rispetto al limite del piano, con una stima delle foto che si possono ancora caricare."""

    def __init__(self, cloud):
        super().__init__()
        self.cloud = cloud
        self.dati = None
        self.setMinimumWidth(330)
        self.setFixedHeight(64)
        self.setToolTip("Spazio occupato dalle foto online (versioni per gli invitati, non i RAW).\n"
                        "Il limite è quello del piano Supabase: si alza passando al piano a pagamento.")

    def aggiorna(self):
        try:
            self.dati = self.cloud.spazio()
        except Exception:
            self.dati = None
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        d = self.dati or {}
        usati, limite, n = int(d.get("usati", 0)), int(d.get("limite", 0)), int(d.get("foto", 0))
        p.setFont(QFont("Sora", 11, QFont.DemiBold))
        p.setPen(QColor(TX))
        p.drawText(QRectF(0, 0, self.width(), 22), Qt.AlignLeft | Qt.AlignVCenter, "Spazio online")
        p.setFont(QFont("Inter", 10))
        p.setPen(QColor(MU))
        destra = f"{misura(usati)} di {misura(limite)}" if limite else "…"
        p.drawText(QRectF(0, 0, self.width(), 22), Qt.AlignRight | Qt.AlignVCenter, destra)
        r = QRectF(0, 30, self.width(), 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(130, 160, 255, 36))
        p.drawRoundedRect(r, 4, 4)
        fr = min(1.0, usati / limite) if limite else 0
        if fr > 0:
            from PySide6.QtGui import QLinearGradient
            g = QLinearGradient(r.topLeft(), r.topRight())
            if fr > 0.9:
                g.setColorAt(0, QColor(OR)); g.setColorAt(1, QColor("#FF5A5A"))
            else:
                g.setColorAt(0, QColor(BL)); g.setColorAt(1, QColor(CY))
            p.setBrush(QBrush(g))
            p.drawRoundedRect(QRectF(r.x(), r.y(), max(8, r.width() * fr), r.height()), 4, 4)
        if limite:
            media = usati / n if n else 450 * 1024
            restano = max(0, int((limite - usati) / media))
            sotto = f"circa {restano:,} foto ancora".replace(",", ".") + f" · {n:,} caricate".replace(",", ".")
            if fr > 0.9:
                sotto = "Quasi pieno: " + sotto
        else:
            sotto = "Calcolo in corso…"
        p.setPen(QColor(OR) if fr > 0.9 else QColor(MU))
        p.drawText(QRectF(0, 44, self.width(), 20), Qt.AlignLeft | Qt.AlignVCenter, sotto)
        p.end()


class Barra(QWidget):
    def __init__(self, nome):
        super().__init__()
        self.nome, self.frazione, self.valore = nome, 0.0, ""
        self.setFixedHeight(22)

    def imposta(self, frazione, valore):
        self.frazione, self.valore = max(0.0, min(1.0, frazione)), valore
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(QFont("Inter", 10))
        p.setPen(QColor(TX))
        p.drawText(QRectF(0, 0, 120, 22), Qt.AlignVCenter | Qt.AlignLeft, self.nome)
        p.setPen(QColor(MU))
        p.drawText(QRectF(self.width() - 76, 0, 76, 22), Qt.AlignVCenter | Qt.AlignRight, self.valore)
        r = QRectF(124, 9, max(10, self.width() - 212), 5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(130, 160, 255, 36))
        p.drawRoundedRect(r, 2.5, 2.5)
        if self.frazione > 0:
            from PySide6.QtGui import QLinearGradient
            g = QLinearGradient(r.topLeft(), r.topRight())
            g.setColorAt(0, QColor(BL)); g.setColorAt(1, QColor(CY))
            p.setBrush(g)
            p.drawRoundedRect(QRectF(r.x(), r.y(), r.width() * self.frazione, 5), 2.5, 2.5)


def qr_pixmap(testo, lato=132):
    import qrcode
    q = qrcode.QRCode(border=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(testo)
    q.make(fit=True)
    m = q.get_matrix()
    n = len(m)
    pm = QPixmap(lato * 2, lato * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#FFFFFF")); p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(0, 0, lato * 2, lato * 2), 24, 24)
    c = (lato * 2 - 16) / n
    p.setBrush(QColor("#0A0F1E"))
    for y, riga in enumerate(m):
        for x, v in enumerate(riga):
            if v:
                p.drawRect(QRectF(8 + x * c, 8 + y * c, c + 0.5, c + 0.5))
    p.end()
    pm.setDevicePixelRatio(2)
    return pm


ETICHETTE = {"volti": ("volti", "rgba(77,141,255,90)", "#BFD4FF", "#4D8DFF"),
             "per_tutti": ("Senza persone", "rgba(255,255,255,40)", "#E6EBF7", "#9AA6C4"),
             "da_controllare": ("Da controllare", "rgba(255,138,61,70)", "#FFC49E", "#FF8A3D"),
             "assegnata": ("Assegnata a mano", "rgba(139,92,255,80)", "#D9CCFF", "#8B5CFF"),
             "album": ("Album", "rgba(59,231,255,45)", "#C9F8FF", "#3BE7FF")}


def icona_foto(img, d):
    """Miniatura con il badge giusto: album (pubblica), assegnata a mano, volti, da controllare."""
    if d.get("album_id"):
        return miniatura(img, "album", d["n_volti"], testo=d.get("album_nome") or "Album")
    if d.get("manuale"):
        return miniatura(img, "assegnata", d["n_volti"])
    return miniatura(img, d["stato"], d["n_volti"])


def miniatura(img_bytes_o_path, stato, n_volti, lato=(196, 131), testo=None):
    """Miniatura arrotondata con il badge di stato disegnato sopra."""
    im = QImage()
    if isinstance(img_bytes_o_path, (bytes, bytearray)):
        im.loadFromData(img_bytes_o_path)
    elif img_bytes_o_path and os.path.exists(img_bytes_o_path):
        im.load(str(img_bytes_o_path))
    W, H = lato
    pm = QPixmap(W * 2, H * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, W * 2, H * 2), 26, 26)
    p.setClipPath(path)
    p.fillRect(QRectF(0, 0, W * 2, H * 2), QColor("#1B2540"))
    if not im.isNull():
        s = im.scaled(W * 2, H * 2, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        p.drawImage(QPointF((W * 2 - s.width()) / 2, (H * 2 - s.height()) / 2), s)
    p.setClipping(False)
    t0, sfondo, colore, bordo = ETICHETTE.get(stato, ETICHETTE["volti"])
    testo = testo or t0
    if stato == "volti":
        testo = f"{n_volti} volt{'o' if n_volti == 1 else 'i'}" if n_volti else "volti"
    f = QFont("Inter", 19, QFont.DemiBold)
    p.setFont(f)
    testo = p.fontMetrics().elidedText(testo, Qt.ElideRight, W * 2 - 60)
    tw = p.fontMetrics().horizontalAdvance(testo) + 28
    r = QRectF(W * 2 - tw - 14, 14, tw, 40)
    bg = QColor(sfondo) if not sfondo.startswith("rgba") else QColor(*[int(x) for x in sfondo[5:-1].split(",")])
    p.setBrush(QColor(8, 12, 26, 170)); p.setPen(Qt.NoPen)
    p.drawRoundedRect(r, 20, 20)
    p.setBrush(bg); p.setPen(QPen(QColor(bordo), 2))
    p.drawRoundedRect(r, 20, 20)
    p.setPen(QColor(colore))
    p.drawText(r, Qt.AlignCenter, testo)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


# ---------------- lavoro in sottofondo ----------------
_MOTORE = None


def motore():
    global _MOTORE
    if _MOTORE is None:
        from motore import Motore
        _MOTORE = Motore()
    return _MOTORE


class Importa(QThread):
    avanzamento = Signal(int, int, str)
    foto = Signal(dict)
    errore = Signal(str)

    def __init__(self, cloud, evento, files):
        super().__init__()
        self.cloud, self.evento, self.files, self.stop = cloud, evento, files, False

    def run(self):
        from motore import jpeg
        try:
            from motore import assicura_modelli
            assicura_modelli(lambda fatto, tot: self.avanzamento.emit(0, 1, f"Scarico il modello di riconoscimento: {fatto * 100 // max(tot, 1)}% (solo la prima volta)"))
            m = motore()
        except Exception as e:
            self.errore.emit(f"Il motore volti non si avvia: {e}")
            return
        try:
            albs = self.cloud.album(self.evento["id"])
        except Exception:
            albs = []
        alb = albs[0]["id"] if albs else None
        nome_alb = albs[0]["name"] if albs else None
        cache = CACHE / self.evento["id"]
        cache.mkdir(parents=True, exist_ok=True)
        tot = len(self.files)
        for i, f in enumerate(self.files):
            if self.stop:
                break
            self.avanzamento.emit(i, tot, os.path.basename(f))
            try:
                img = m.leggi(f)
                if img is None:
                    raise ValueError("file non leggibile")
                v = m.volti(img)
                if v:
                    stato = "volti"
                elif m.persone_viste == 0 and m.quota_persona(img) < 0.03:
                    stato = "per_tutti"        # nessuna persona: allestimento, dettagli, prodotti
                else:
                    stato = "da_controllare"   # persone senza volto utilizzabile: decide il fotografo
                web, th = jpeg(img, 2048, 85), jpeg(img, 480, 80)
                pid = self.cloud.carica_foto(self.evento["id"], web, th, img.shape[1], img.shape[0], v,
                                             album_id=alb if stato == "per_tutti" else None, stato=stato)
                (cache / f"{pid}.jpg").write_bytes(th)
                in_album = alb if stato == "per_tutti" else None
                self.foto.emit({"id": pid, "stato": stato, "n_volti": len(v), "mini": str(cache / f"{pid}.jpg"),
                                "album_id": in_album, "album_nome": nome_alb if in_album else None,
                                "boxes": [x["box"] for x in v], "path": f"{self.evento['id']}/{pid}.jpg"})
            except Exception as e:
                self.errore.emit(f"{os.path.basename(f)}: {e}")
        self.avanzamento.emit(tot, tot, "")


class ScaricaMiniature(QThread):
    pronta = Signal(str, bytes)

    def __init__(self, cloud, evento, foto):
        super().__init__()
        self.cloud, self.evento, self.foto = cloud, evento, foto

    def run(self):
        import httpx
        cache = CACHE / self.evento["id"]
        cache.mkdir(parents=True, exist_ok=True)
        mancanti = [f for f in self.foto if not (cache / f"{f['id']}.jpg").exists()]
        for i in range(0, len(mancanti), 100):
            blocco = mancanti[i:i + 100]
            try:
                links = self.cloud.link_temporanei([f["thumb_path"] for f in blocco])
            except Exception:
                return
            for f in blocco:
                u = links.get(f["thumb_path"])
                if not u:
                    continue
                if u.startswith("/"):
                    u = self.cloud.sb.supabase_url.rstrip("/") + "/storage/v1" + u
                try:
                    data = httpx.get(u, timeout=30).content
                    (cache / f"{f['id']}.jpg").write_bytes(data)
                    self.pronta.emit(f["id"], data)
                except Exception:
                    pass


class CaricaPersone(QThread):
    """Raggruppa i volti dell'evento per persona e prepara un ritaglio del volto di ognuna."""
    pronte = Signal(list)
    volto = Signal(int, bytes)
    errore = Signal(str)

    def __init__(self, cloud, evento):
        super().__init__()
        self.cloud, self.evento = cloud, evento

    def run(self):
        import httpx
        import numpy as np
        import cv2
        try:
            persone = self.cloud.persone(self.evento["id"])
        except Exception as e:
            self.errore.emit(str(e))
            return
        self.pronte.emit(persone)
        cache = CACHE / self.evento["id"] / "volti"
        cache.mkdir(parents=True, exist_ok=True)
        try:
            links = self.cloud.link_temporanei([p["path"] for p in persone if p["path"]])
        except Exception:
            links = {}
        for i, p in enumerate(persone):
            box = p.get("box") or [0, 0, 1, 1]
            nome = cache / f"{p['photo_id']}_{int(box[0] * 1e4)}_{int(box[1] * 1e4)}.jpg"
            try:
                if not nome.exists():
                    u = links.get(p["path"])
                    if not u:
                        continue
                    if u.startswith("/"):
                        u = self.cloud.sb.supabase_url.rstrip("/") + "/storage/v1" + u
                    img = cv2.imdecode(np.frombuffer(httpx.get(u, timeout=30).content, np.uint8), cv2.IMREAD_COLOR)
                    h, w = img.shape[:2]
                    x, y, bw, bh = box[0] * w, box[1] * h, box[2] * w, box[3] * h
                    lato = max(bw, bh) * 1.8
                    cx, cy = x + bw / 2, y + bh / 2
                    x0, y0 = int(max(0, cx - lato / 2)), int(max(0, cy - lato / 2))
                    x1, y1 = int(min(w, cx + lato / 2)), int(min(h, cy + lato / 2))
                    ritaglio = cv2.resize(img[y0:y1, x0:x1], (192, 192), interpolation=cv2.INTER_AREA)
                    nome.write_bytes(cv2.imencode(".jpg", ritaglio, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes())
                self.volto.emit(i, nome.read_bytes())
            except Exception:
                pass


def volto_tondo(dati, lato=96, scelto=False):
    im = QImage()
    if dati:
        im.loadFromData(dati)
    pm = QPixmap(lato * 2, lato * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    m = 8
    cerchio = QPainterPath()
    cerchio.addEllipse(QRectF(m, m, lato * 2 - 2 * m, lato * 2 - 2 * m))
    p.setClipPath(cerchio)
    p.fillRect(pm.rect(), QColor("#1B2540"))
    if not im.isNull():
        s = im.scaled(lato * 2, lato * 2, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        p.drawImage(QPointF((lato * 2 - s.width()) / 2, (lato * 2 - s.height()) / 2), s)
    p.setClipping(False)
    if scelto:
        g = QConicalGradient(lato, lato, 90)
        g.setColorAt(0, QColor(CY)); g.setColorAt(0.5, QColor(BL)); g.setColorAt(1, QColor(VI))
        p.setPen(QPen(QBrush(g), 7)); p.setBrush(Qt.NoBrush)
        p.drawEllipse(QRectF(m, m, lato * 2 - 2 * m, lato * 2 - 2 * m))
        p.setPen(Qt.NoPen); p.setBrush(QColor(BL))
        p.drawEllipse(QRectF(lato * 2 - 58, lato * 2 - 58, 46, 46))
        p.setPen(QPen(QColor("white"), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        path = QPainterPath(QPointF(lato * 2 - 46, lato * 2 - 36))
        path.lineTo(QPointF(lato * 2 - 38, lato * 2 - 27)); path.lineTo(QPointF(lato * 2 - 24, lato * 2 - 44))
        p.drawPath(path)
    p.end()
    pm.setDevicePixelRatio(2)
    ic = QIcon()
    ic.addPixmap(pm, QIcon.Normal)
    ic.addPixmap(pm, QIcon.Selected)    # niente velo di selezione: lo stato lo mostra l'anello
    return ic


class SceltaPersone(QDialog):
    """Il fotografo indica chi c'è in una foto senza volto leggibile: la foto arriverà a quelle persone col selfie."""

    def __init__(self, cloud, evento, foto, quante, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Chi c'è in questa foto?")
        self.setStyleSheet(QSS)
        self.persone, self.facce = [], {}
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 26, 28, 24)
        v.setSpacing(14)
        h = QHBoxLayout(); h.setSpacing(18)
        anteprima = QLabel()
        im = QPixmap(foto["mini"]) if foto.get("mini") and os.path.exists(foto["mini"]) else QPixmap()
        if not im.isNull():
            anteprima.setPixmap(im.scaled(220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        anteprima.setFixedWidth(224)
        h.addWidget(anteprima, 0, Qt.AlignTop)
        col = QVBoxLayout(); col.setSpacing(6)
        col.addWidget(etichetta("Chi c'è in questa foto?" if quante == 1 else f"Chi c'è in queste {quante} foto?", "h2"))
        col.addWidget(etichetta("Seleziona una o più persone. Quando faranno il selfie, troveranno anche questa foto. "
                                "Le persone sono raggruppate dai volti riconosciuti nell'evento.", "muto", wrap=True))
        self.stato = etichetta("Raggruppo i volti dell'evento…", "muto")
        col.addWidget(self.stato)
        col.addStretch(1)
        h.addLayout(col, 1)
        v.addLayout(h)
        self.lista = QListWidget()
        self.lista.setViewMode(QListView.IconMode)
        self.lista.setResizeMode(QListView.Adjust)
        self.lista.setMovement(QListView.Static)
        self.lista.setIconSize(QSize(96, 96))
        self.lista.setGridSize(QSize(118, 136))
        self.lista.setSpacing(4)
        self.lista.setSelectionMode(QListWidget.MultiSelection)
        self.lista.setStyleSheet("QListWidget::item:selected { background: transparent; } QListWidget::item { color: #9AA6C4; }")
        self.lista.itemSelectionChanged.connect(self.aggiorna_scelta)
        v.addWidget(self.lista, 1)
        b = QHBoxLayout()
        a = QPushButton("Annulla"); a.setObjectName("secondario"); a.clicked.connect(self.reject)
        self.ok = QPushButton("Assegna"); self.ok.setObjectName("primario"); self.ok.setEnabled(False); self.ok.clicked.connect(self.accept)
        b.addStretch(1); b.addWidget(a); b.addWidget(self.ok)
        v.addLayout(b)
        self.resize(760, 640)
        self.lavoro = CaricaPersone(cloud, evento)
        self.lavoro.pronte.connect(self.mostra)
        self.lavoro.volto.connect(self.mostra_volto)
        self.lavoro.errore.connect(lambda e: self.stato.setText(f"Errore: {e}"))
        self.lavoro.start()

    def mostra(self, persone):
        self.persone = persone
        if not persone:
            self.stato.setText("In questo evento non c'è ancora nessun volto riconosciuto.")
            return
        self.stato.setText("1 persona riconosciuta" if len(persone) == 1 else f"{len(persone)} persone riconosciute")
        for i, p in enumerate(persone):
            it = QListWidgetItem(volto_tondo(None), f"{p['n_foto']} foto")
            it.setTextAlignment(Qt.AlignHCenter)
            it.setData(Qt.UserRole, i)
            self.lista.addItem(it)

    def mostra_volto(self, i, dati):
        self.facce[i] = dati
        it = self.lista.item(i)
        if it:
            it.setIcon(volto_tondo(dati, scelto=it.isSelected()))

    def aggiorna_scelta(self):
        for k in range(self.lista.count()):
            it = self.lista.item(k)
            it.setIcon(volto_tondo(self.facce.get(k), scelto=it.isSelected()))
        n = len(self.lista.selectedItems())
        self.ok.setEnabled(n > 0)
        self.ok.setText("Assegna" if n <= 1 else f"Assegna a {n} persone")

    def codici_scelti(self):
        return [self.persone[it.data(Qt.UserRole)]["codice"] for it in self.lista.selectedItems()]

    def done(self, r):
        self.lavoro.wait(3000)
        super().done(r)


# ---------------- schermate ----------------
class Accesso(QWidget):
    entrato = Signal()

    def __init__(self, cloud):
        super().__init__()
        self.cloud = cloud
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        c = card()
        c.setFixedWidth(420)
        v = QVBoxLayout(c)
        v.setContentsMargins(36, 36, 36, 36)
        v.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(icona("logo", lato=44).pixmap(44, 44))
        v.addWidget(logo)
        v.addWidget(etichetta("Nova Picture", "titolo"))
        v.addWidget(etichetta("Accedi con l'account del fotografo.", "muto"))
        self.email, self.pwd = QLineEdit(), QLineEdit()
        self.email.setPlaceholderText("Email")
        self.pwd.setPlaceholderText("Password")
        self.pwd.setEchoMode(QLineEdit.Password)
        self.pwd.returnPressed.connect(self.entra)
        v.addWidget(self.email)
        v.addWidget(self.pwd)
        self.msg = etichetta("", "muto", wrap=True)
        v.addWidget(self.msg)
        b = QPushButton("Entra")
        b.setObjectName("primario")
        b.clicked.connect(self.entra)
        alone(b)
        v.addWidget(b)
        r = QPushButton("Crea un account")
        r.setObjectName("secondario")
        r.clicked.connect(self.registra)
        v.addWidget(r)
        lay.addWidget(c)

    def entra(self):
        try:
            self.cloud.accedi(self.email.text().strip(), self.pwd.text())
            self.entrato.emit()
        except Exception as e:
            self.msg.setText(f"Accesso non riuscito: {e}")

    def registra(self):
        try:
            self.cloud.registrati(self.email.text().strip(), self.pwd.text())
            self.msg.setText("Account creato: conferma l'indirizzo dall'email che hai ricevuto, poi entra.")
        except Exception as e:
            self.msg.setText(f"Registrazione non riuscita: {e}")


class NuovoEvento(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuovo evento")
        self.setStyleSheet(QSS)
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 28, 28, 28)
        v.setSpacing(12)
        v.addWidget(etichetta("Nuovo evento", "h2"))
        self.nome, self.cliente = QLineEdit(), QLineEdit()
        self.nome.setPlaceholderText("Nome dell'evento")
        self.cliente.setPlaceholderText("Cliente (facoltativo)")
        v.addWidget(self.nome)
        v.addWidget(self.cliente)
        h = QHBoxLayout()
        a = QPushButton("Annulla"); a.setObjectName("secondario"); a.clicked.connect(self.reject)
        o = QPushButton("Crea evento"); o.setObjectName("primario"); o.clicked.connect(self.accept)
        h.addWidget(a); h.addWidget(o)
        v.addLayout(h)
        self.resize(420, 260)


def conferma_eliminazione(parent, domanda, dettaglio):
    box = QMessageBox(parent)
    box.setWindowTitle("Nova Picture")
    box.setIcon(QMessageBox.Warning)
    box.setText(domanda)
    box.setInformativeText(dettaglio)
    annulla = box.addButton("Annulla", QMessageBox.RejectRole)
    elimina = box.addButton("Elimina", QMessageBox.DestructiveRole)
    box.setDefaultButton(annulla)
    box.exec()
    return box.clickedButton() is elimina


class Eventi(QWidget):
    apri = Signal(dict)

    def __init__(self, cloud):
        super().__init__()
        self.cloud = cloud
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(20)
        testa = card()
        h = QHBoxLayout(testa)
        h.setContentsMargins(28, 24, 28, 24)
        col = QVBoxLayout()
        col.addWidget(etichetta("I tuoi eventi", "titolo"))
        col.addWidget(etichetta("Crea un evento, carica le foto: i volti si analizzano su questo computer.", "muto"))
        h.addLayout(col)
        h.addStretch()
        self.spazio = SpazioArchivio(self.cloud)
        h.addWidget(self.spazio)
        h.addSpacing(28)
        b = QPushButton(" Nuovo evento")
        b.setIcon(icona("piu", "#FFFFFF", 18))
        b.setObjectName("primario")
        b.clicked.connect(self.nuovo)
        alone(b)
        h.addWidget(b)
        v.addWidget(testa)
        self.lista = QListWidget()
        self.lista.setViewMode(QListView.IconMode)
        self.lista.setResizeMode(QListView.Adjust)
        self.lista.setGridSize(QSize(300, 130))
        self.lista.setSpacing(10)
        self.lista.setMovement(QListView.Static)
        self.lista.itemDoubleClicked.connect(lambda it: self.apri.emit(it.data(Qt.UserRole)))
        self.lista.itemClicked.connect(lambda it: self.apri.emit(it.data(Qt.UserRole)))
        self.lista.setContextMenuPolicy(Qt.CustomContextMenu)
        self.lista.customContextMenuRequested.connect(self.menu_evento)
        contenitore = card()
        cv = QVBoxLayout(contenitore)
        cv.setContentsMargins(20, 20, 20, 20)
        cv.addWidget(self.lista)
        v.addWidget(contenitore, 1)

    def aggiorna(self):
        self.spazio.aggiorna()
        self.lista.clear()
        try:
            evs = self.cloud.eventi()
        except Exception as e:
            QMessageBox.warning(self, "Nova Picture", f"Impossibile leggere gli eventi: {e}")
            return
        for e in evs:
            it = QListWidgetItem(self.icona_evento(e), "")
            it.setData(Qt.UserRole, e)
            it.setSizeHint(QSize(290, 120))
            self.lista.addItem(it)
        self.lista.setIconSize(QSize(280, 110))

    @staticmethod
    def icona_evento(e):
        W, H = 280, 110
        pm = QPixmap(W * 2, H * 2)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(255, 255, 255, 10)); p.setPen(QPen(QColor(130, 160, 255, 60), 2))
        p.drawRoundedRect(QRectF(1, 1, W * 2 - 2, H * 2 - 2), 28, 28)
        p.setPen(QColor(TX)); p.setFont(QFont("Sora", 22, QFont.DemiBold))
        p.drawText(QRectF(28, 26, W * 2 - 56, 60), Qt.AlignLeft | Qt.AlignVCenter, p.fontMetrics().elidedText(e["name"], Qt.ElideRight, W * 2 - 56))
        p.setPen(QColor(MU)); p.setFont(QFont("Inter", 17))
        sotto = (e.get("client_name") or "Senza cliente") + " · " + e["created_at"][:10]
        p.drawText(QRectF(28, 96, W * 2 - 56, 40), Qt.AlignLeft | Qt.AlignVCenter, sotto)
        p.setPen(QColor("#8FB6FF")); p.setFont(QFont("Inter", 16, QFont.DemiBold))
        p.drawText(QRectF(28, 150, W * 2 - 56, 40), Qt.AlignLeft | Qt.AlignVCenter, "Apri l'evento →")
        p.end()
        pm.setDevicePixelRatio(2)
        return QIcon(pm)

    def menu_evento(self, pos):
        it = self.lista.itemAt(pos)
        if not it:
            return
        e = it.data(Qt.UserRole)
        m = QMenu(self)
        a_apri = m.addAction("Apri")
        m.addSeparator()
        a_elimina = m.addAction("Elimina evento…")
        scelta = m.exec(self.lista.mapToGlobal(pos))
        if scelta == a_apri:
            self.apri.emit(e)
        elif scelta == a_elimina:
            self.elimina(e)

    def elimina(self, e):
        if not conferma_eliminazione(self, f"Eliminare l'evento «{e['name']}»?",
                                     "Verranno cancellate tutte le foto, i volti e l'album. Il QR code e la pagina "
                                     "degli invitati smetteranno di funzionare.\n\nNon si può annullare."):
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.cloud.elimina_evento(e["id"])
            import shutil
            shutil.rmtree(CACHE / e["id"], ignore_errors=True)
        except Exception as ex:
            QMessageBox.warning(self, "Nova Picture", f"Evento non eliminato: {ex}")
        finally:
            QApplication.restoreOverrideCursor()
        self.aggiorna()

    def nuovo(self):
        d = NuovoEvento(self)
        if d.exec() and d.nome.text().strip():
            try:
                ev = self.cloud.crea_evento(d.nome.text().strip(), d.cliente.text().strip())
                self.aggiorna()
                self.apri.emit(ev)
            except Exception as e:
                QMessageBox.warning(self, "Nova Picture", f"Evento non creato: {e}")


MIME_FOTO = "application/x-novapicture-foto"


class GrigliaFoto(QListWidget):
    """Griglia delle foto: si trascinano le foto selezionate sopra un album."""

    def __init__(self):
        super().__init__()
        self._inizio = None

    def mousePressEvent(self, e):
        self._inizio = e.position().toPoint() if e.button() == Qt.LeftButton else None
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._inizio is not None and (e.buttons() & Qt.LeftButton) and \
                (e.position().toPoint() - self._inizio).manhattanLength() > QApplication.startDragDistance() * 2:
            it = self.itemAt(self._inizio)
            if it is not None and it.isSelected():
                sel = self.selectedItems()
                ids = [x.data(Qt.UserRole)["id"] for x in sel]
                mime = QMimeData()
                mime.setData(MIME_FOTO, QByteArray("\n".join(ids).encode()))
                drag = QDrag(self)
                drag.setMimeData(mime)
                pm = it.icon().pixmap(QSize(120, 80))
                if len(ids) > 1:
                    p = QPainter(pm)
                    p.setRenderHint(QPainter.Antialiasing)
                    p.setBrush(QColor(BL)); p.setPen(Qt.NoPen)
                    p.drawEllipse(QRectF(pm.width() / pm.devicePixelRatio() - 34, 4, 30, 30))
                    p.setPen(QColor("white")); p.setFont(QFont("Inter", 10, QFont.DemiBold))
                    p.drawText(QRectF(pm.width() / pm.devicePixelRatio() - 34, 4, 30, 30), Qt.AlignCenter, str(len(ids)))
                    p.end()
                drag.setPixmap(pm)
                self._inizio = None
                drag.exec(Qt.CopyAction)
                return
        super().mouseMoveEvent(e)


class ListaAlbum(QListWidget):
    """Colonna degli album: accetta le foto trascinate dalla griglia."""
    rilasciate = Signal(str, list)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(False)
        self._sotto = None

    def _album_a(self, pos):
        it = self.itemAt(pos)
        return it if it is not None and it.data(Qt.UserRole) not in (None, "__tutte") else None

    def dragEnterEvent(self, e):
        if e.mimeData().hasFormat(MIME_FOTO):
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        it = self._album_a(e.position().toPoint())
        if it is not None:
            self.setCurrentItem(it)
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e):
        it = self._album_a(e.position().toPoint())
        if it is None:
            e.ignore()
            return
        ids = bytes(e.mimeData().data(MIME_FOTO)).decode().split("\n")
        e.acceptProposedAction()
        self.rilasciate.emit(it.data(Qt.UserRole), [x for x in ids if x])


class ScaricaGrande(QThread):
    """Scarica la versione grande (2048 px) di una foto per l'anteprima, e la tiene in cache."""
    pronta = Signal(str, bytes)

    def __init__(self, cloud, evento, d):
        super().__init__()
        self.cloud, self.evento, self.d = cloud, evento, d

    def run(self):
        import httpx
        f = CACHE / self.evento["id"] / "grandi" / f"{self.d['id']}.jpg"
        try:
            if not f.exists():
                f.parent.mkdir(parents=True, exist_ok=True)
                u = self.cloud.link_temporanei([self.d["path"]]).get(self.d["path"])
                if not u:
                    return
                if u.startswith("/"):
                    u = self.cloud.sb.supabase_url.rstrip("/") + "/storage/v1" + u
                f.write_bytes(httpx.get(u, timeout=60).content)
            self.pronta.emit(self.d["id"], f.read_bytes())
        except Exception:
            pass


class Anteprima(QWidget):
    """Pannello laterale con la foto selezionata in grande, i volti riconosciuti e le frecce."""
    chiudi = Signal()
    passa = Signal(int)

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        c = card()
        cv = QVBoxLayout(c)
        cv.setContentsMargins(18, 16, 18, 18)
        cv.setSpacing(12)
        testa = QHBoxLayout()
        self.titolo = etichetta("Anteprima", "h2")
        testa.addWidget(self.titolo)
        testa.addStretch()
        self.b_prec, self.b_succ, b_x = QPushButton(), QPushButton(), QPushButton()
        for b, ic, tip in ((self.b_prec, "sinistra", "Foto precedente (←)"), (self.b_succ, "destra", "Foto successiva (→)"), (b_x, "chiudi", "")):
            b.setObjectName("secondario")
            b.setIcon(icona(ic, TX, 18))
            b.setIconSize(QSize(18, 18))
            b.setFixedSize(44, 44)
            b.setStyleSheet("padding: 0; min-height: 44px;")
            if tip:
                b.setToolTip(tip)
            testa.addWidget(b)
        self.b_prec.clicked.connect(lambda: self.passa.emit(-1))
        self.b_succ.clicked.connect(lambda: self.passa.emit(1))
        b_x.clicked.connect(self.chiudi.emit)
        b_x.setToolTip("Chiudi l'anteprima (Esc)")
        cv.addLayout(testa)
        self.foto = QLabel()
        self.foto.setAlignment(Qt.AlignCenter)
        self.foto.setMinimumHeight(260)
        self.foto.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        cv.addWidget(self.foto, 1)
        self.info = etichetta("", "muto", wrap=True)
        cv.addWidget(self.info)
        self.t_volti = QPushButton("Mostra i volti riconosciuti")
        self.t_volti.setObjectName("tab")
        self.t_volti.setCheckable(True)
        self.t_volti.setChecked(True)
        self.t_volti.toggled.connect(lambda _: self._disegna())
        cv.addWidget(self.t_volti, 0, Qt.AlignLeft)
        v.addWidget(c)
        self._img, self._d = QImage(), None

    def mostra(self, d, dati=None):
        self._d = d
        im = QImage()
        if dati:
            im.loadFromData(dati)
        elif d.get("mini") and os.path.exists(d["mini"]):
            im.load(d["mini"])
        self._img = im
        stato = {"volti": "Con volti", "da_controllare": "Da controllare", "per_tutti": "Senza persone"}.get(d["stato"], d["stato"])
        parti = [stato]
        if d.get("n_volti"):
            parti.append(f"{d['n_volti']} volt{'o' if d['n_volti'] == 1 else 'i'} riconosciut{'o' if d['n_volti'] == 1 else 'i'}")
        if d.get("manuale"):
            n = d.get("n_assegnate", 0)
            parti.append(f"assegnata a mano a {n} person{'a' if n == 1 else 'e'}")
        parti.append(f"nell'album «{d['album_nome']}» (pubblica)" if d.get("album_id") else "non in un album (privata)")
        self.info.setText(" · ".join(parti))
        self.t_volti.setVisible(bool(d.get("boxes")))
        self._disegna()

    def aggiorna_grande(self, pid, dati):
        if self._d and self._d["id"] == pid:
            self.mostra(self._d, dati)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._disegna()

    def _disegna(self):
        if self._img.isNull():
            self.foto.setText("Anteprima non disponibile")
            return
        w, h = max(50, self.foto.width()), max(50, self.foto.height())
        r = self.devicePixelRatioF()
        im = self._img.scaled(int(w * r), int(h * r), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pm = QPixmap.fromImage(im)
        if self.t_volti.isChecked() and self._d and self._d.get("boxes"):
            p = QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(CY), max(2, int(2.5 * r))))
            p.setBrush(Qt.NoBrush)
            for b in self._d["boxes"]:
                if b:
                    p.drawRoundedRect(QRectF(b[0] * pm.width(), b[1] * pm.height(), b[2] * pm.width(), b[3] * pm.height()), 8 * r, 8 * r)
            p.end()
        pm.setDevicePixelRatio(r)
        self.foto.setPixmap(pm)


class Evento(QWidget):
    def __init__(self, cloud):
        super().__init__()
        self.cloud, self.evento, self.lavoro, self.scarica = cloud, None, None, None
        self.items = {}
        self.albums = []                  # [{"id","name","sort"}]
        self.filtro_album = "__tutte"
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(20)

        # --- colonna album ---
        ac = card()
        acv = QVBoxLayout(ac)
        acv.setContentsMargins(16, 18, 16, 16)
        acv.setSpacing(8)
        acv.addWidget(etichetta("Album", "h2"))
        acv.addWidget(etichetta("Visibili a tutti gli invitati. Trascina qui le foto.", "muto", wrap=True))
        self.lista_album = ListaAlbum()
        self.lista_album.setSpacing(2)
        self.lista_album.setStyleSheet("QListWidget::item { padding: 10px 10px; border-radius: 10px; }"
                                       "QListWidget::item:selected { background: rgba(77,141,255,55); color: #FFFFFF; }"
                                       "QListWidget::item:hover { background: rgba(255,255,255,12); }")
        self.lista_album.itemClicked.connect(self.scegli_album)
        self.lista_album.rilasciate.connect(self.metti_in_album)
        self.lista_album.setContextMenuPolicy(Qt.CustomContextMenu)
        self.lista_album.customContextMenuRequested.connect(self.menu_album)
        acv.addWidget(self.lista_album, 1)
        b_nuovo = QPushButton(" Nuovo album")
        b_nuovo.setIcon(icona("piu", TX, 16))
        b_nuovo.setObjectName("secondario")
        b_nuovo.clicked.connect(lambda: self.nuovo_album())
        acv.addWidget(b_nuovo)
        ac.setFixedWidth(230)
        root.addWidget(ac)

        # --- colonna centrale ---
        centro = QVBoxLayout()
        centro.setSpacing(20)
        self.testa = card()
        th = QHBoxLayout(self.testa)
        th.setContentsMargins(28, 22, 28, 22)
        info = QVBoxLayout()
        info.setSpacing(4)
        self.sotto = etichetta("", "muto")
        self.titolo = etichetta("", "titolo")
        info.addWidget(self.sotto)
        info.addWidget(self.titolo)
        numeri = QHBoxLayout()
        numeri.setSpacing(22)
        self.n = {}
        for k, t in [("foto", "foto"), ("con_volti", "con volti"), ("in_album", "negli album"), ("da_controllare", "da controllare")]:
            box = QHBoxLayout()
            box.setSpacing(6)
            self.n[k] = etichetta("0", "numero")
            box.addWidget(self.n[k])
            box.addWidget(etichetta(t, "muto"))
            numeri.addLayout(box)
        numeri.addStretch()
        info.addSpacing(6)
        info.addLayout(numeri)
        th.addLayout(info, 1)
        bott = QHBoxLayout()
        bott.setAlignment(Qt.AlignTop)
        self.b_vista = QPushButton(" Vista invitato")
        self.b_vista.setIcon(icona("occhio", TX, 18))
        self.b_vista.setObjectName("secondario")
        self.b_vista.clicked.connect(self.vista_invitato)
        self.b_carica = QPushButton(" Carica foto")
        self.b_carica.setIcon(icona("carica", "#FFFFFF", 18))
        self.b_carica.setObjectName("primario")
        self.b_carica.clicked.connect(self.carica)
        alone(self.b_carica)
        bott.addWidget(self.b_vista)
        bott.addWidget(self.b_carica)
        th.addLayout(bott)
        centro.addWidget(self.testa)

        galleria = card()
        gv = QVBoxLayout(galleria)
        gv.setContentsMargins(22, 18, 22, 18)
        gv.setSpacing(14)
        riga = QHBoxLayout()
        self.titolo_griglia = etichetta("Tutte le foto", "h2")
        riga.addWidget(self.titolo_griglia)
        riga.addStretch()
        self.tabs = QButtonGroup(self)
        self.tabs.setExclusive(True)
        self.tab_btn = {}
        for k, t in [("tutte", "Tutte"), ("volti", "Con volti"), ("da_controllare", "Da controllare"), ("fuori", "Fuori dagli album")]:
            b = QPushButton(t)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.clicked.connect(self.filtra)
            self.tabs.addButton(b)
            self.tab_btn[k] = b
            riga.addWidget(b)
        self.tab_btn["tutte"].setChecked(True)
        gv.addLayout(riga)
        self.griglia = GrigliaFoto()
        self.griglia.setViewMode(QListView.IconMode)
        self.griglia.setResizeMode(QListView.Adjust)
        self.griglia.setIconSize(QSize(196, 131))
        self.griglia.setGridSize(QSize(206, 142))
        self.griglia.setMovement(QListView.Static)
        self.griglia.setUniformItemSizes(True)
        self.griglia.setSelectionMode(QListWidget.ExtendedSelection)
        self.griglia.setContextMenuPolicy(Qt.CustomContextMenu)
        self.griglia.customContextMenuRequested.connect(self.menu_foto)
        self.griglia.itemSelectionChanged.connect(self.selezione_cambiata)
        gv.addWidget(self.griglia, 1)
        self.vuoto = etichetta("Nessuna foto ancora. Premi «Carica foto» e scegli la cartella dell'evento (RAW o JPG).", "muto", wrap=True)
        gv.addWidget(self.vuoto)
        centro.addWidget(galleria, 1)
        root.addLayout(centro, 1)

        # --- colonna destra ---
        destra = QVBoxLayout()
        destra.setSpacing(20)
        a = card()
        ah = QHBoxLayout(a)
        ah.setContentsMargins(22, 20, 22, 20)
        ah.setSpacing(18)
        self.anello = Anello()
        ah.addWidget(self.anello)
        av = QVBoxLayout()
        av.addWidget(etichetta("Analisi volti", "h2"))
        self.stato_analisi = etichetta("Fatta su questo computer: i volti non vengono inviati a nessuno.", "muto", wrap=True)
        av.addWidget(self.stato_analisi)
        ah.addLayout(av, 1)
        destra.addWidget(a)

        q = card()
        qv = QVBoxLayout(q)
        qv.setContentsMargins(22, 20, 22, 20)
        qv.addWidget(etichetta("QR per gli invitati", "h2"))
        qh = QHBoxLayout()
        qh.setSpacing(16)
        self.qr = QLabel()
        self.qr.setFixedSize(132, 132)
        qh.addWidget(self.qr)
        qc = QVBoxLayout()
        qc.addWidget(etichetta("Un solo QR: le foto di ognuno e gli album pubblici.", "muto", wrap=True))
        self.b_qr = QPushButton(" Salva QR")
        self.b_qr.setIcon(icona("stampa", TX, 16))
        self.b_qr.setObjectName("secondario")
        self.b_qr.clicked.connect(self.salva_qr)
        qc.addWidget(self.b_qr)
        qh.addLayout(qc, 1)
        qv.addLayout(qh)
        destra.addWidget(q)

        pr = card()
        pv = QVBoxLayout(pr)
        pv.setContentsMargins(22, 16, 22, 16)
        pv.setSpacing(10)
        pv.addWidget(etichetta("Privacy", "h2"))
        self.t_selfie = Interruttore(True)
        self.t_selfie.toggled.connect(lambda on: self.salva_impostazione(face_search=on))
        pv.addLayout(self.riga_opzione("Ricerca con selfie", "Ognuno vede solo le sue foto", self.t_selfie))
        self.giorni = QComboBox()
        for g in (7, 30, 60, 90):
            self.giorni.addItem(f"{g} giorni", g)
        self.giorni.currentIndexChanged.connect(lambda _: self.salva_impostazione(face_retention_days=self.giorni.currentData()))
        pv.addLayout(self.riga_opzione("Cancella i volti dopo", "Le foto restano", self.giorni))
        self.t_password = Interruttore(False)
        self.t_password.toggled.connect(self.cambia_protezione)
        pv.addLayout(self.riga_opzione("Proteggi con password", "Facoltativa: la dai tu agli invitati", self.t_password))
        self.password = QLineEdit()
        self.password.setPlaceholderText("Scrivi la password e premi Invio")
        self.password.setMaxLength(40)
        self.password.editingFinished.connect(self.salva_password)
        self.password.setVisible(False)
        pv.addWidget(self.password)
        destra.addWidget(pr)

        st = card()
        stv = QVBoxLayout(st)
        stv.setContentsMargins(22, 16, 22, 16)
        stv.setSpacing(8)
        sth = QHBoxLayout()
        sth.addWidget(etichetta("Invitati", "h2"))
        sth.addStretch()
        b_agg = QPushButton("Aggiorna")
        b_agg.setObjectName("tab")
        b_agg.clicked.connect(self.aggiorna_statistiche)
        sth.addWidget(b_agg)
        stv.addLayout(sth)
        gr = QGridLayout()
        gr.setHorizontalSpacing(14)
        gr.setVerticalSpacing(2)
        self.stat = {}
        for i, (k, t) in enumerate([("accessi", "hanno aperto l'album"), ("selfie_persone", "hanno fatto il selfie"),
                                    ("download_persone", "hanno scaricato"), ("foto_scaricate", "foto scaricate")]):
            n = etichetta("–", "numero")
            self.stat[k] = n
            gr.addWidget(n, (i // 2) * 2, i % 2)
            gr.addWidget(etichetta(t, "muto"), (i // 2) * 2 + 1, i % 2)
        stv.addLayout(gr)
        self.stat_nota = etichetta("Conteggi anonimi per dispositivo.", "muto", wrap=True)
        stv.addWidget(self.stat_nota)
        destra.addWidget(st)

        so = card()
        sv = QVBoxLayout(so)
        sv.setContentsMargins(22, 18, 22, 18)
        sv.setSpacing(12)
        sv.addWidget(etichetta("Caricamento", "h2"))
        self.b_foto = Barra("Foto caricate")
        self.b_corrente = etichetta("", "muto", wrap=True)
        sv.addWidget(self.b_foto)
        sv.addWidget(self.b_corrente)
        sv.addSpacing(6)
        self.spazio = SpazioArchivio(self.cloud)
        self.spazio.setMinimumWidth(0)
        sv.addWidget(self.spazio)
        sv.addStretch()
        destra.addWidget(so, 1)
        destra.setContentsMargins(0, 0, 0, 0)
        dw_in = QWidget()
        dw_in.setLayout(destra)
        dw = QScrollArea()
        dw.setWidget(dw_in)
        dw.setWidgetResizable(True)
        dw.setFrameShape(QFrame.NoFrame)
        dw.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        dw.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        self.anteprima = Anteprima()
        self.anteprima.chiudi.connect(self.chiudi_anteprima)
        self.anteprima.passa.connect(self.passa_anteprima)
        self.pila_destra = QStackedWidget()
        self.pila_destra.addWidget(dw)
        self.pila_destra.addWidget(self.anteprima)
        self.pila_destra.setFixedWidth(400)
        root.addWidget(self.pila_destra)
        self._scaricamenti = set()

    @staticmethod
    def riga_opzione(titolo, sotto, controllo):
        h = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(etichetta(titolo))
        col.addWidget(etichetta(sotto, "muto"))
        h.addLayout(col, 1)
        h.addWidget(controllo)
        return h

    # --- dati ---
    def apri(self, ev):
        self.evento = ev
        self.titolo.setText(ev["name"])
        self.sotto.setText((ev.get("client_name") or "Senza cliente") + " · creato il " + ev["created_at"][:10])
        self.qr.setPixmap(qr_pixmap(self.cloud.url_invitati(ev["slug"])))
        self.t_selfie.blockSignals(True); self.t_selfie.setChecked(ev.get("face_search", True)); self.t_selfie.blockSignals(False)
        pw = ev.get("password_invitati") or ""
        self.t_password.blockSignals(True); self.t_password.setChecked(bool(pw)); self.t_password.blockSignals(False)
        self.password.setText(pw)
        self.password.setVisible(bool(pw))
        self.aggiorna_statistiche()
        self.spazio.aggiorna()
        i = self.giorni.findData(ev.get("face_retention_days", 30))
        self.giorni.blockSignals(True); self.giorni.setCurrentIndex(max(0, i)); self.giorni.blockSignals(False)
        self.griglia.clear()
        self.items.clear()
        self.b_corrente.setText("")
        self.pila_destra.setCurrentIndex(0)
        try:
            self.albums = self.cloud.album(ev["id"])
        except Exception:
            self.albums = []
        self.filtro_album = "__tutte"
        try:
            foto = self.cloud.foto(ev["id"])
        except Exception as e:
            foto = []
            self.b_corrente.setText(f"Errore di lettura: {e}")
        cache = CACHE / ev["id"]
        for f in foto:
            vv = f.get("faces") or []
            nv = sum(1 for x in vv if not x.get("manuale"))
            nm = sum(1 for x in vv if x.get("manuale"))
            self.aggiungi({"id": f["id"], "stato": f["stato"], "n_volti": nv, "manuale": nm > 0 and nv == 0, "n_assegnate": nm,
                           "mini": str(cache / f"{f['id']}.jpg"), "album_id": f.get("album_id"),
                           "album_nome": self.nome_album(f.get("album_id")), "path": f.get("storage_path"),
                           "boxes": [x["box"] for x in vv if not x.get("manuale") and x.get("box")]}, aggiorna=False)
        self.disegna_album()
        self.aggiorna_numeri()
        if foto:
            t = ScaricaMiniature(self.cloud, ev, foto)
            t.pronta.connect(self.miniatura_pronta)
            self._scaricamenti.add(t)
            t.finished.connect(lambda t=t: (self._scaricamenti.discard(t), t.deleteLater()))
            t.start()

    def aggiungi(self, d, aggiorna=True):
        it = QListWidgetItem(icona_foto(d["mini"], d), "")
        it.setData(Qt.UserRole, d)
        self.griglia.addItem(it)
        self.items[d["id"]] = it
        self.vuoto.setVisible(False)
        self.filtra()
        if aggiorna:
            self.aggiorna_numeri(locale=True)

    def miniatura_pronta(self, pid, data):
        it = self.items.get(pid)
        if it:
            d = it.data(Qt.UserRole)
            it.setIcon(icona_foto(data, d))

    def aggiorna_numeri(self, locale=False):
        ds = [self.griglia.item(i).data(Qt.UserRole) for i in range(self.griglia.count())]
        if self.filtro_album != "__tutte":
            ds_vista = [d for d in ds if d.get("album_id") == self.filtro_album]
        else:
            ds_vista = ds
        c = {"foto": len(ds), "con_volti": sum(d["stato"] == "volti" for d in ds),
             "in_album": sum(bool(d.get("album_id")) for d in ds), "da_controllare": sum(d["stato"] == "da_controllare" for d in ds)}
        for k, v in c.items():
            self.n[k].setText(str(v))
        conta = {"tutte": len(ds_vista), "volti": sum(d["stato"] == "volti" for d in ds_vista),
                 "da_controllare": sum(d["stato"] == "da_controllare" for d in ds_vista),
                 "fuori": sum(not d.get("album_id") for d in ds_vista)}
        nomi = {"tutte": "Tutte", "volti": "Con volti", "da_controllare": "Da controllare", "fuori": "Fuori dagli album"}
        for k, b in self.tab_btn.items():
            b.setText(f"{nomi[k]} · {conta[k]}")
        self.disegna_album(solo_numeri=True)
        self.vuoto.setVisible(c["foto"] == 0)
        if not (self.lavoro and self.lavoro.isRunning()):
            self.anello.imposta(1.0 if c["foto"] else 0.0, "100%" if c["foto"] else "—", f"{c['foto']} foto")
            self.b_foto.imposta(1.0 if c["foto"] else 0.0, f"{c['foto']}")

    def filtra(self):
        k = next((k for k, b in self.tab_btn.items() if b.isChecked()), "tutte")
        for i in range(self.griglia.count()):
            it = self.griglia.item(i)
            d = it.data(Qt.UserRole)
            vis = self.filtro_album == "__tutte" or d.get("album_id") == self.filtro_album
            if k == "fuori":
                vis = vis and not d.get("album_id")
            elif k != "tutte":
                vis = vis and d["stato"] == k
            it.setHidden(not vis)
        self.tab_btn["fuori"].setVisible(self.filtro_album == "__tutte")

    # --- azioni ---
    def carica(self):
        if self.lavoro and self.lavoro.isRunning():
            self.lavoro.stop = True
            self.b_carica.setText(" Interruzione…")
            return
        cartella = QFileDialog.getExistingDirectory(self, "Scegli la cartella delle foto dell'evento")
        if not cartella:
            return
        from motore import IMG_EXT
        files = sorted(str(p) for p in Path(cartella).rglob("*") if p.suffix.lower() in IMG_EXT and not p.name.startswith("."))
        if not files:
            QMessageBox.information(self, "Nova Picture", "In questa cartella non ci sono foto (RAW o JPG).")
            return
        self.spazio.aggiorna()
        d = self.spazio.dati or {}
        if d.get("limite"):
            media = d["usati"] / d["foto"] if d.get("foto") else 450 * 1024
            restano = max(0, int((d["limite"] - d["usati"]) / media))
            if len(files) > restano:
                r = QMessageBox.question(self, "Nova Picture",
                                         f"Stai per caricare {len(files)} foto, ma nello spazio online ne entrano circa {restano}.\n\n"
                                         "Le foto oltre il limite potrebbero non caricarsi. Vuoi procedere lo stesso?",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if r != QMessageBox.Yes:
                    return
        self.lavoro = Importa(self.cloud, self.evento, files)
        self.lavoro.avanzamento.connect(self.avanza)
        self.lavoro.foto.connect(self.aggiungi)
        self.lavoro.errore.connect(lambda m: self.b_corrente.setText("Attenzione: " + m))
        self.lavoro.finished.connect(self.finito)
        self.b_carica.setText(" Interrompi")
        self.stato_analisi.setText("Avvio del motore volti…")
        self.lavoro.start()

    def avanza(self, i, tot, nome):
        self.anello.imposta(i / tot if tot else 0, f"{int(100 * i / tot) if tot else 0}%", f"{i} di {tot}")
        self.b_foto.imposta(i / tot if tot else 0, f"{i}/{tot}")
        self.stato_analisi.setText("Fatta su questo computer: i volti non vengono inviati a nessuno.")
        if nome:
            self.b_corrente.setText(f"Sto elaborando {nome}")

    def finito(self):
        self.b_carica.setText(" Carica foto")
        self.b_corrente.setText("Caricamento completato.")
        self.aggiorna_numeri()
        self.spazio.aggiorna()

    def menu_foto(self, pos):
        sel = self.griglia.selectedItems()
        if not sel:
            return
        m = QMenu(self)
        da_assegnare = [it for it in sel if it.data(Qt.UserRole)["stato"] == "da_controllare" or it.data(Qt.UserRole).get("manuale")]
        a_chi = m.addAction("Indica chi c'è…") if da_assegnare else None
        assegnate = [it for it in sel if it.data(Qt.UserRole).get("manuale")]
        a_togli = m.addAction("Togli l'assegnazione") if assegnate else None
        if a_chi or a_togli:
            m.addSeparator()
        sm = m.addMenu("Metti nell'album")
        verso = {}
        for a in self.albums:
            verso[sm.addAction(a["name"])] = a["id"]
        if self.albums:
            sm.addSeparator()
        a_nuovo = sm.addAction("Nuovo album…")
        in_album = [it for it in sel if it.data(Qt.UserRole).get("album_id")]
        a_fuori = m.addAction("Togli dall'album") if in_album else None
        m.addSeparator()
        a_elimina = m.addAction("Elimina la foto…" if len(sel) == 1 else f"Elimina {len(sel)} foto…")
        scelta = m.exec(self.griglia.mapToGlobal(pos))
        if scelta is None:
            return
        ids = [it.data(Qt.UserRole)["id"] for it in sel]
        if scelta == a_elimina:
            self.elimina_foto(sel)
        elif scelta == a_chi:
            self.indica_persone(da_assegnare)
        elif scelta == a_togli:
            self.applica_persone(assegnate, [])
        elif scelta == a_nuovo:
            a = self.nuovo_album()
            if a:
                self.metti_in_album(a["id"], ids)
        elif scelta == a_fuori:
            self.metti_in_album(None, [it.data(Qt.UserRole)["id"] for it in in_album])
        elif scelta in verso:
            self.metti_in_album(verso[scelta], ids)

    # --- album ---
    def nome_album(self, album_id):
        return next((a["name"] for a in self.albums if a["id"] == album_id), None) if album_id else None

    def disegna_album(self, solo_numeri=False):
        ds = [self.griglia.item(i).data(Qt.UserRole) for i in range(self.griglia.count())]
        conta = {}
        for d in ds:
            if d.get("album_id"):
                conta[d["album_id"]] = conta.get(d["album_id"], 0) + 1
        if solo_numeri and self.lista_album.count() == len(self.albums) + 1:
            self.lista_album.item(0).setText(f"Tutte le foto  ·  {len(ds)}")
            for k, a in enumerate(self.albums, 1):
                self.lista_album.item(k).setText(f"{a['name']}  ·  {conta.get(a['id'], 0)}")
            return
        self.lista_album.clear()
        it = QListWidgetItem(icona("griglia", MU, 18), f"Tutte le foto  ·  {len(ds)}")
        it.setData(Qt.UserRole, "__tutte")
        self.lista_album.addItem(it)
        for a in self.albums:
            it = QListWidgetItem(icona("album", CY, 18), f"{a['name']}  ·  {conta.get(a['id'], 0)}")
            it.setData(Qt.UserRole, a["id"])
            it.setToolTip("Pubblico: lo vedono tutti gli invitati. Trascina qui le foto.")
            self.lista_album.addItem(it)
        for k in range(self.lista_album.count()):
            if self.lista_album.item(k).data(Qt.UserRole) == self.filtro_album:
                self.lista_album.setCurrentRow(k)

    def scegli_album(self, it):
        self.filtro_album = it.data(Qt.UserRole)
        self.titolo_griglia.setText("Tutte le foto" if self.filtro_album == "__tutte" else self.nome_album(self.filtro_album))
        if self.filtro_album != "__tutte" and self.tab_btn["fuori"].isChecked():
            self.tab_btn["tutte"].setChecked(True)
        self.filtra()
        self.aggiorna_numeri()

    def nuovo_album(self):
        nome, ok = QInputDialog.getText(self, "Nuovo album", "Nome dell'album (es. Allestimento, Prodotti):")
        nome = (nome or "").strip()[:40]
        if not ok or not nome:
            return None
        try:
            a = self.cloud.crea_album(self.evento["id"], nome)
        except Exception as e:
            QMessageBox.warning(self, "Nova Picture", f"Album non creato: {e}")
            return None
        self.albums.append(a)
        self.disegna_album()
        return a

    def menu_album(self, pos):
        it = self.lista_album.itemAt(pos)
        if not it or it.data(Qt.UserRole) == "__tutte":
            return
        aid = it.data(Qt.UserRole)
        k = next(i for i, a in enumerate(self.albums) if a["id"] == aid)
        m = QMenu(self)
        a_rin = m.addAction("Rinomina…")
        a_su = m.addAction("Sposta su") if k > 0 else None
        a_giu = m.addAction("Sposta giù") if k < len(self.albums) - 1 else None
        m.addSeparator()
        a_el = m.addAction("Elimina album…")
        scelta = m.exec(self.lista_album.mapToGlobal(pos))
        if scelta is None:
            return
        try:
            if scelta == a_rin:
                nome, ok = QInputDialog.getText(self, "Rinomina album", "Nuovo nome:", text=self.albums[k]["name"])
                nome = (nome or "").strip()[:40]
                if ok and nome:
                    self.cloud.rinomina_album(aid, nome)
                    self.albums[k]["name"] = nome
                    self.ridisegna_foto(lambda d: d.get("album_id") == aid)
                    if self.filtro_album == aid:
                        self.titolo_griglia.setText(nome)
            elif scelta in (a_su, a_giu):
                j = k - 1 if scelta == a_su else k + 1
                self.albums[k], self.albums[j] = self.albums[j], self.albums[k]
                self.cloud.ordina_album([a["id"] for a in self.albums])
            elif scelta == a_el:
                n = sum(1 for i in range(self.griglia.count()) if self.griglia.item(i).data(Qt.UserRole).get("album_id") == aid)
                if not conferma_eliminazione(self, f"Eliminare l'album «{self.albums[k]['name']}»?",
                                             f"Le {n} foto che contiene non vengono cancellate: escono dall'album e tornano private."
                                             if n != 1 else "La foto che contiene non viene cancellata: esce dall'album e torna privata."):
                    return
                self.cloud.elimina_album(aid)
                self.albums.pop(k)
                self.ridisegna_foto(lambda d: d.get("album_id") == aid, album_id=None)
                if self.filtro_album == aid:
                    self.filtro_album = "__tutte"
                    self.titolo_griglia.setText("Tutte le foto")
                    self.filtra()
        except Exception as e:
            QMessageBox.warning(self, "Nova Picture", f"Operazione non riuscita: {e}")
        self.disegna_album()
        self.aggiorna_numeri()

    def ridisegna_foto(self, condizione, **campi):
        for i in range(self.griglia.count()):
            it = self.griglia.item(i)
            d = it.data(Qt.UserRole)
            if condizione(d):
                d.update(campi)
                d["album_nome"] = self.nome_album(d.get("album_id"))
                it.setData(Qt.UserRole, d)
                it.setIcon(icona_foto(d["mini"], d))

    def metti_in_album(self, album_id, ids):
        ids = [x for x in ids if x in self.items]
        if not ids:
            return
        if album_id:
            con_volti = [x for x in ids if self.items[x].data(Qt.UserRole).get("n_volti") or self.items[x].data(Qt.UserRole).get("manuale")]
            if con_volti:
                n = len(con_volti)
                box = QMessageBox(self)
                box.setWindowTitle("Nova Picture")
                box.setIcon(QMessageBox.Question)
                box.setText(("In questa foto c'è" if n == 1 else f"In {n} di queste foto ci sono") + " dei volti riconosciuti.")
                box.setInformativeText(f"Nell'album «{self.nome_album(album_id)}» la vedranno tutti gli invitati, non solo le persone ritratte. Vuoi renderla pubblica?"
                                       if n == 1 else f"Nell'album «{self.nome_album(album_id)}» le vedranno tutti gli invitati, non solo le persone ritratte. Vuoi renderle pubbliche?")
                no = box.addButton("Annulla", QMessageBox.RejectRole)
                solo = box.addButton("Solo quelle senza volti", QMessageBox.NoRole) if n < len(ids) else None
                si = box.addButton("Sì, rendile pubbliche" if n > 1 else "Sì, rendila pubblica", QMessageBox.AcceptRole)
                box.setDefaultButton(no)
                box.exec()
                c = box.clickedButton()
                if c is no:
                    return
                if solo is not None and c is solo:
                    ids = [x for x in ids if x not in con_volti]
                    if not ids:
                        return
        try:
            self.cloud.metti_in_album(ids, album_id)
        except Exception as e:
            QMessageBox.warning(self, "Nova Picture", f"Foto non spostate: {e}")
            return
        scelti = set(ids)
        self.ridisegna_foto(lambda d: d["id"] in scelti, album_id=album_id)
        self.filtra()
        self.aggiorna_numeri()
        self.b_corrente.setText((f"{len(ids)} foto nell'album «{self.nome_album(album_id)}»." if album_id
                                 else f"{len(ids)} foto tolte dagli album: ora sono private."))
        if self.pila_destra.currentIndex() == 1 and self.anteprima._d and self.anteprima._d["id"] in scelti:
            self.anteprima.mostra(self.items[self.anteprima._d["id"]].data(Qt.UserRole))

    # --- anteprima ---
    def selezione_cambiata(self):
        sel = self.griglia.selectedItems()
        if len(sel) == 1:
            self.apri_anteprima(sel[0])

    def apri_anteprima(self, it):
        d = it.data(Qt.UserRole)
        self.anteprima.mostra(d)
        self.pila_destra.setCurrentIndex(1)
        if d.get("path"):
            # ogni download resta vivo finché non finisce: se si passa veloce da una foto all'altra,
            # sostituire il riferimento distruggeva un thread ancora in corsa e il programma si chiudeva
            t = ScaricaGrande(self.cloud, self.evento, d)
            t.pronta.connect(self.anteprima.aggiorna_grande)
            self._scaricamenti.add(t)
            t.finished.connect(lambda t=t: (self._scaricamenti.discard(t), t.deleteLater()))
            t.start()

    def chiudi_anteprima(self):
        self.pila_destra.setCurrentIndex(0)

    def passa_anteprima(self, passo):
        visibili = [self.griglia.item(i) for i in range(self.griglia.count()) if not self.griglia.item(i).isHidden()]
        if not visibili:
            return
        cur = self.griglia.currentItem()
        k = visibili.index(cur) if cur in visibili else 0
        k = max(0, min(len(visibili) - 1, k + passo))
        self.griglia.clearSelection()
        self.griglia.setCurrentItem(visibili[k])
        visibili[k].setSelected(True)
        self.griglia.scrollToItem(visibili[k])

    def elimina_foto(self, items):
        n = len(items)
        if not conferma_eliminazione(self, "Eliminare questa foto?" if n == 1 else f"Eliminare {n} foto?",
                                     "Spariranno anche dalla pagina degli invitati. Le foto originali sul tuo disco non vengono toccate.\n\nNon si può annullare."):
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.cloud.elimina_foto(self.evento["id"], [it.data(Qt.UserRole)["id"] for it in items])
            for it in items:
                d = it.data(Qt.UserRole)
                self.items.pop(d["id"], None)
                self.griglia.takeItem(self.griglia.row(it))
                try:
                    os.remove(d["mini"])
                except OSError:
                    pass
        except Exception as e:
            QMessageBox.warning(self, "Nova Picture", f"Foto non eliminate: {e}")
        finally:
            QApplication.restoreOverrideCursor()
        self.aggiorna_numeri()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Delete, Qt.Key_Backspace) and self.griglia.selectedItems():
            self.elimina_foto(self.griglia.selectedItems())
        elif e.key() == Qt.Key_Escape and self.pila_destra.currentIndex() == 1:
            self.chiudi_anteprima()
        elif e.key() in (Qt.Key_Left, Qt.Key_Right) and self.pila_destra.currentIndex() == 1:
            self.passa_anteprima(-1 if e.key() == Qt.Key_Left else 1)
        else:
            super().keyPressEvent(e)

    def indica_persone(self, items):
        dlg = SceltaPersone(self.cloud, self.evento, items[0].data(Qt.UserRole), len(items), self)
        if dlg.exec() == QDialog.Accepted:
            self.applica_persone(items, dlg.codici_scelti())

    def applica_persone(self, items, codici):
        for it in items:
            d = it.data(Qt.UserRole)
            try:
                stato = self.cloud.assegna_persone(self.evento["id"], d["id"], codici)
            except Exception as e:
                QMessageBox.warning(self, "Nova Picture", f"Assegnazione non salvata: {e}")
                continue
            d.update(stato=stato, manuale=bool(codici), n_assegnate=len(codici))
            it.setData(Qt.UserRole, d)
            it.setIcon(icona_foto(d["mini"], d))
        self.aggiorna_numeri()
        self.filtra()

    def cambia_protezione(self, on):
        self.password.setVisible(on)
        if on:
            self.password.setFocus()
            if self.password.text().strip():
                self.salva_password()
        else:
            self.salva_impostazione(password_invitati=None)
            self.b_corrente.setText("Password tolta: l'album si apre con il solo QR.")

    def salva_password(self):
        pw = self.password.text().strip()
        if not self.evento or not self.t_password.isChecked() or not pw or pw == (self.evento.get("password_invitati") or ""):
            return
        self.salva_impostazione(password_invitati=pw)
        self.b_corrente.setText(f"Password impostata: «{pw}». Dalla agli invitati insieme al QR.")

    def aggiorna_statistiche(self):
        if not self.evento:
            return
        try:
            d = self.cloud.statistiche(self.evento["id"])
        except Exception:
            return
        for k, lab in self.stat.items():
            lab.setText(str(d.get(k, 0)))
        self.stat_nota.setText(f"Conteggi anonimi per dispositivo · {d.get('selfie', 0)} ricerche, {d.get('visite', 0)} aperture in tutto.")

    def salva_impostazione(self, **campi):
        if self.evento:
            try:
                self.cloud.aggiorna_evento(self.evento["id"], **campi)
                self.evento.update(campi)
            except Exception as e:
                QMessageBox.warning(self, "Nova Picture", f"Impostazione non salvata: {e}")

    def vista_invitato(self):
        if self.evento:
            webbrowser.open(self.cloud.url_invitati(self.evento["slug"]))

    def salva_qr(self):
        if not self.evento:
            return
        f, _ = QFileDialog.getSaveFileName(self, "Salva il QR", f"QR {self.evento['name']}.png", "Immagine PNG (*.png)")
        if f:
            import qrcode
            qrcode.make(self.cloud.url_invitati(self.evento["slug"]), box_size=20, border=2).save(f)


class Finestra(QMainWindow):
    def __init__(self):
        super().__init__()
        from cloud import Cloud
        self.setWindowTitle("Nova Picture")
        self.resize(1440, 900)
        self.setMinimumSize(1180, 760)
        self.cloud = Cloud()
        sf = Sfondo()
        sf.setObjectName("radice")
        self.setCentralWidget(sf)
        h = QHBoxLayout(sf)
        h.setContentsMargins(24, 24, 24, 24)
        h.setSpacing(20)
        self.rail = card()
        self.rail.setFixedWidth(76)
        rv = QVBoxLayout(self.rail)
        rv.setContentsMargins(14, 18, 14, 18)
        rv.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(icona("logo", lato=36).pixmap(36, 36))
        logo.setAlignment(Qt.AlignCenter)
        rv.addWidget(logo)
        rv.addSpacing(10)
        self.gruppo = QButtonGroup(self)
        self.b_eventi = self.bottone_rail("eventi", "Eventi", rv)
        self.b_evento = self.bottone_rail("foto", "Evento aperto", rv)
        rv.addStretch()
        b_esci = QPushButton()
        b_esci.setObjectName("rail")
        b_esci.setIcon(icona("esci", MU))
        b_esci.setIconSize(QSize(22, 22))
        b_esci.setToolTip("Esci")
        b_esci.clicked.connect(self.esci)
        rv.addWidget(b_esci)
        h.addWidget(self.rail)
        self.pile = QStackedWidget()
        h.addWidget(self.pile, 1)
        self.accesso = Accesso(self.cloud)
        self.eventi = Eventi(self.cloud)
        self.evento = Evento(self.cloud)
        for w in (self.accesso, self.eventi, self.evento):
            self.pile.addWidget(w)
        self.accesso.entrato.connect(self.mostra_eventi)
        self.eventi.apri.connect(self.apri_evento)
        self.b_eventi.clicked.connect(self.mostra_eventi)
        self.b_evento.clicked.connect(lambda: self.pile.setCurrentWidget(self.evento) if self.evento.evento else None)
        self.rail.setVisible(False)
        self.pile.setCurrentWidget(self.accesso)

    def bottone_rail(self, nome, suggerimento, layout):
        b = QPushButton()
        b.setObjectName("rail")
        b.setCheckable(True)
        b.setIcon(icona(nome, "#8FB6FF"))
        b.setIconSize(QSize(22, 22))
        b.setToolTip(suggerimento)
        self.gruppo.addButton(b)
        layout.addWidget(b, 0, Qt.AlignHCenter)
        return b

    def mostra_eventi(self):
        self.rail.setVisible(True)
        self.b_eventi.setChecked(True)
        self.eventi.aggiorna()
        self.pile.setCurrentWidget(self.eventi)

    def apri_evento(self, ev):
        self.b_evento.setChecked(True)
        self.evento.apri(ev)
        self.pile.setCurrentWidget(self.evento)

    def esci(self):
        try:
            self.cloud.esci()
        except Exception:
            pass
        self.rail.setVisible(False)
        self.pile.setCurrentWidget(self.accesso)


def _registro_errori():
    """Ogni errore finisce in un file leggibile e, se possibile, in un avviso a schermo:
    un programma a finestre non ha console, senza questo si chiuderebbe in silenzio."""
    import traceback, datetime
    if sys.platform == "darwin":
        cartella = Path.home() / "Library" / "Logs" / "Nova Picture"
    elif sys.platform == "win32":
        cartella = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Nova Picture"
    else:
        cartella = Path.home() / ".novapicture"
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / "errori.log"

    def scrivi(tipo, valore, tb):
        testo = "".join(traceback.format_exception(tipo, valore, tb))
        with open(file, "a", encoding="utf-8") as f:
            f.write(f"\n--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ---\n{testo}")
        sys.stderr.write(testo)
        try:
            if QApplication.instance() and "--finestra" not in sys.argv:
                QMessageBox.critical(None, "Nova Picture", f"Si è verificato un errore.\n\nDettagli salvati in:\n{file}\n\n{valore}")
        except Exception:
            pass
    sys.excepthook = scrivi
    return file


def main():
    if "--prova" in sys.argv:          # usato dalla costruzione automatica: verifica che i moduli si carichino
        import motore, cloud, qrcode, rawpy, onnxruntime, mediapipe  # noqa: F401
        print("Nova Picture: moduli ok")
        if "--finestra" not in sys.argv:
            return
    log = _registro_errori()
    if "--finestra" in sys.argv:       # nella prova automatica, se qualcosa si blocca stampa dove
        import faulthandler
        faulthandler.dump_traceback_later(20, exit=True)
    try:
        _avvia()
    except SystemExit:
        raise
    except BaseException:
        sys.excepthook(*sys.exc_info())
        raise


def _avvia():
    app = QApplication(sys.argv)
    app.setApplicationName("Nova Picture")
    for f in (BASE / "font").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    app.setFont(QFont("Inter", 10))
    app.setStyleSheet(QSS)
    app.setWindowIcon(icona("logo", lato=64))
    w = Finestra()
    w.show()
    if "--finestra" in sys.argv:       # prova automatica: apre la finestra vera e la richiude dopo 3 secondi
        def fine():
            print("Nova Picture: finestra ok")
            app.quit()
        QTimer.singleShot(3000, fine)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
