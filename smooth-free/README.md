# Smooth-Free — 실시간 미팅 번역기 (무료·오프라인)

Zoom / Meet / Discord 음성을 **실시간 전사 + 번역**해 창에 자막으로 보여줍니다.
Whisper(전사) + Argos(번역)를 **내 PC에서 로컬 실행** → 비용 0, 사용량 무제한, 음성 외부 유출 없음.
Whisper가 언어를 **자동 감지**하므로 영·한뿐 아니라 프랑스어·중국어·일본어 등도 번역됩니다.

---

## 실행 방법 — 더블클릭 한 번

> Python만 미리 깔려 있으면 됩니다. 없으면 https://www.python.org/downloads/
> (Windows 설치 시 **"Add Python to PATH" 체크** 필수)

| OS | 실행 파일 |
|----|-----------|
| **Windows** | `run_windows.bat` 더블클릭 |
| **macOS** | `run_mac.command` 더블클릭 |

처음 한 번은 환경 준비 + 모델 다운로드로 몇 분 걸립니다. 이후엔 바로 창이 뜹니다.

> macOS에서 "확인되지 않은 개발자" 경고가 뜨면: `run_mac.command`를 **우클릭 → 열기 → 열기**.

창이 뜨면:
1. **입력 장치** 선택 (아래 참고)
2. **모델 / 번역 대상** 선택
3. **▶ 시작** 클릭

---

## 입력 장치 — 가장 중요

기본값은 **마이크**라 *내가 말하는 것*만 번역됩니다.
**상대방 목소리를 번역하려면** '루프백' 장치를 골라야 합니다.

- **Windows**: `스테레오 믹스(Stereo Mix)` 선택. 목록에 없으면 → 소리 설정 → 녹음 탭 → 우클릭 → "사용 안 함 장치 표시"로 활성화. 안 되면 [VB-CABLE](https://vb-audio.com/Cable/) 설치.
- **macOS**: [BlackHole](https://existential.audio/blackhole/)(무료) 설치 → `Audio MIDI Setup`에서 **다중 출력 장치** 만들어 스피커+BlackHole 동시 선택 → 시스템 출력을 그걸로 → 목록에서 **BlackHole** 선택.
- **Linux**: 이름이 **`...monitor`**로 끝나는 장치 선택 (추가 설치 불필요).

장치가 안 보이면 창의 **[장치 새로고침]** 클릭.

---

## (선택) Python 없이 도는 단독 실행파일(.exe) 만들기

이 PC에서 딱 한 번 빌드하면, 이후엔 Python 없이 더블클릭으로 도는 exe가 나옵니다.

1. `build_windows.bat` **더블클릭** (macOS는 `build_mac.command`)
2. 자동으로 설치 → 빌드 진행 (수 분)
3. 완성: `dist\SmoothFree\SmoothFree.exe`

주의:
- `dist\SmoothFree` **폴더 전체**를 함께 옮겨야 동작합니다(폴더 안 exe 실행).
- **첫 실행 때만** Whisper 모델·번역 언어팩 다운로드로 인터넷이 필요합니다. 이후엔 오프라인.
- 빌드는 `SmoothFree.spec`이 av(ffmpeg)·onnxruntime·ctranslate2·portaudio 등 숨은 바이너리를 자동 수집하도록 설정되어 있어, 별도 조정 없이 통과하도록 맞춰뒀습니다.

---

## 튜닝 (`config.py`, 선택 사항)

창에서 대부분 설정되지만, 세밀 조정은 `config.py`에서:

| 항목 | 설명 |
|---|---|
| `SILENCE_MS` | 침묵 이만큼이면 문장 끊어 번역 (지연↔정확) |
| `VAD_AGGRESSIVENESS` | 0~3, 잡음 많으면 3 |
| `SOURCE_LANGUAGE` | `None`=자동. `"en"` 고정 시 더 빠름 |
| `DEVICE` | `auto`/`cuda`/`cpu`. GPU 있으면 `medium`도 실시간 |

---

## 상용 제품(Smooth AI)과의 차이

|  | 이 도구 | 상용 |
|---|---|---|
| 비용 | **무료·무제한** | 구독 |
| 프라이버시 | **완전 로컬** | 서버 처리 |
| 전사·번역 | ✅ | ✅ |
| 지연 | 발화 단위(수백 ms~) | 더 낮게 최적화 |
| 답변 자동제안·회의록 요약·표현 교정 | ✖ (추가 개발 가능) | ✅ |

전사·번역이라는 핵심은 동일합니다. 답변 제안·회의록 요약 등 LLM 기능은
로컬 LLM(Ollama+Llama)이나 API를 붙여 확장 가능합니다.

---

## 파일 구성

- `app.py` — GUI 프로그램 (기본 실행 대상)
- `main.py` — 커맨드라인 버전 (`python main.py`)
- `audio_capture.py` / `segmenter.py` / `transcriber.py` / `translator.py` / `overlay.py` — 파이프라인 모듈
- `config.py` — 설정
- `run_*.{bat,command}` — 더블클릭 실행기
- `build_*.{bat,command}` + `SmoothFree.spec` — 단독 실행파일(.exe) 빌드
