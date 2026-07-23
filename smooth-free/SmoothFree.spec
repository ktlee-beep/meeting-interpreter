# -*- mode: python ; coding: utf-8 -*-
# Smooth-Free 단독 실행파일 빌드 스펙.
# faster-whisper / ctranslate2 / av(ffmpeg) / onnxruntime / argostranslate /
# sounddevice(portaudio) 의 바이너리·데이터를 자동으로 모두 수집합니다.
# 설치 안 된 패키지는 건너뛰므로 어떤 환경에서도 빌드가 깨지지 않습니다.

from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []

# 반드시 통째로 수집해야 하는 패키지들 (숨은 바이너리/데이터 포함)
PACKAGES = [
    "faster_whisper",   # 전사 엔진 + assets(VAD 등)
    "ctranslate2",      # whisper/argos 추론 백엔드 (native)
    "av",               # PyAV = 내장 ffmpeg (오디오 디코딩)
    "onnxruntime",      # faster-whisper 보조
    "tokenizers",       # whisper 토크나이저
    "huggingface_hub",  # 모델 다운로드
    "argostranslate",   # 번역
    "sentencepiece",    # argos 토크나이저
    "sounddevice",      # 오디오 캡처 + portaudio DLL
    "numpy",
]

for pkg in PACKAGES:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
        print(f"[spec] collected: {pkg}")
    except Exception as e:
        print(f"[spec] skip {pkg}: {e}")

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SmoothFree",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,   # 첫 빌드는 콘솔 유지 → 오류/로딩상황이 보임
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="SmoothFree",
)
