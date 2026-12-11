# -*- mode: python ; coding: utf-8 -*-
# Ricetta PyInstaller per Nova Picture (Mac .app e Windows .exe)
import sys
from PyInstaller.utils.hooks import collect_all

datas = [
    ("modelli/face_detection_yunet_2023mar.onnx", "modelli"),
    ("modelli/selfie_multiclass_256x256.tflite", "modelli"),
    ("modelli/LICENSE-AuraFace.md", "modelli"),
    ("font", "font"),
]
binaries, hiddenimports = [], []
for pacchetto in ("mediapipe", "onnxruntime", "rawpy"):
    d, b, h = collect_all(pacchetto)
    datas += d; binaries += b; hiddenimports += h

a = Analysis(["app.py"], pathex=["."], datas=datas, binaries=binaries, hiddenimports=hiddenimports,
             excludes=["tkinter", "PySide6.Qt3DCore", "PySide6.QtWebEngineCore", "PySide6.QtQuick3D"], noarchive=False)
pyz = PYZ(a.pure)
icona = "icone/icona.icns" if sys.platform == "darwin" else "icone/icona.ico"
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Nova Picture", console=False, icon=icona)
coll = COLLECT(exe, a.binaries, a.datas, name="Nova Picture")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="Nova Picture.app", icon=icona, bundle_identifier="it.novaprojectagency.novapicture",
                 info_plist={"CFBundleShortVersionString": "0.1.0", "CFBundleVersion": "0.1.0",
                             "CFBundleDisplayName": "Nova Picture", "NSHighResolutionCapable": True,
                             "LSApplicationCategoryType": "public.app-category.photography"})
