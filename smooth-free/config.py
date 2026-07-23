"""
설정 파일 - 여기 값만 바꿔서 튜닝하면 됩니다.
"""

# ── 오디오 입력 ────────────────────────────────────────────────
# None 이면 시스템 기본 입력장치.
# '내가 듣는 소리(상대방 목소리)'를 번역하려면 loopback/monitor 장치 번호를 넣어야 합니다.
#   장치 목록 보기:  python main.py --list-devices
INPUT_DEVICE = None          # 예: 3  (loopback 장치 인덱스)
SAMPLE_RATE = 16000          # Whisper 표준. 건드리지 마세요.

# ── 음성 구간 감지(VAD) ────────────────────────────────────────
VAD_AGGRESSIVENESS = 2       # 0(관대)~3(엄격). 잡음 많으면 3.
SILENCE_MS = 600             # 이만큼 침묵하면 한 발화로 끊어서 번역
MIN_UTTERANCE_MS = 300       # 이보다 짧은 소리는 무시(기침 등)

# ── Whisper (전사) ─────────────────────────────────────────────
# tiny < base < small < medium < large-v3  (뒤로 갈수록 정확·느림)
# 실시간엔 small 권장. GPU 있으면 medium 도 실시간 가능.
WHISPER_MODEL = "small"
# 소스 언어. None = 자동감지(다국어 대응). "en"/"ko" 등으로 고정하면 더 빠르고 정확.
SOURCE_LANGUAGE = None
# "auto" = GPU 있으면 cuda, 없으면 cpu. 강제하려면 "cuda" / "cpu".
DEVICE = "auto"

# ── 번역 ───────────────────────────────────────────────────────
TARGET_LANGUAGE = "ko"       # 번역해서 보여줄 언어 (ko=한국어, en=영어)
# 번역 엔진: "argos"(완전 오프라인·무료) / "none"(전사만)
TRANSLATE_BACKEND = "argos"

# ── 화면 표시 ──────────────────────────────────────────────────
SHOW_OVERLAY = True          # 항상 위 자막창 표시
FONT_SIZE = 22
