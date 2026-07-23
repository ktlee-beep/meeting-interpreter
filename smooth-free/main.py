"""
Smooth-Free : 로컬 실시간 미팅 번역기 (무료·오프라인)
  캡처 -> VAD 발화분할 -> Whisper 전사 -> Argos 번역 -> 자막창

실행:
  python main.py                # 자막창 + 콘솔
  python main.py --no-overlay   # 콘솔만
  python main.py --list-devices # 오디오 장치 목록
"""
import argparse
import queue
import sys
import threading

import config


def worker_loop(utt_q, result_q, transcriber, translator, log):
    """발화 PCM 을 받아 전사+번역해서 결과 큐로."""
    while True:
        pcm = utt_q.get()
        if pcm is None:
            break
        text, lang = transcriber.transcribe(pcm)
        if not text:
            continue
        translated = translator.translate(text, lang)
        line = f"[{lang}] {text}"
        if translated and translated != text:
            line += f"\n   → {translated}"
        log(line)
        result_q.put((f"[{lang}] {text}", translated or ""))


def capture_loop(capture, segmenter, utt_q):
    """오디오 프레임 -> VAD -> 발화 큐."""
    for frame in capture.frames():
        utt = segmenter.push(frame)
        if utt is not None:
            utt_q.put(utt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list-devices", action="store_true")
    ap.add_argument("--no-overlay", action="store_true")
    args = ap.parse_args()

    if args.list_devices:
        from audio_capture import list_devices
        list_devices()
        return

    # 무거운 모듈은 여기서 import (장치 목록만 볼 땐 로딩 안 하도록)
    from audio_capture import AudioCapture
    from segmenter import Segmenter
    from transcriber import Transcriber
    from translator import Translator

    use_overlay = config.SHOW_OVERLAY and not args.no_overlay

    utt_q: "queue.Queue" = queue.Queue()
    result_q: "queue.Queue" = queue.Queue()

    transcriber = Transcriber()
    translator = Translator()
    capture = AudioCapture()
    segmenter = Segmenter()

    def log(line):
        print(line, flush=True)

    capture.start()
    threading.Thread(
        target=capture_loop, args=(capture, segmenter, utt_q), daemon=True
    ).start()
    threading.Thread(
        target=worker_loop,
        args=(utt_q, result_q, transcriber, translator, log),
        daemon=True,
    ).start()

    print("\n▶ 듣는 중입니다. (Ctrl+C 로 종료)\n")

    if use_overlay:
        from overlay import Overlay
        Overlay(result_q).run()  # 메인 스레드에서 GUI
    else:
        try:
            while True:
                result_q.get(timeout=1)  # 콘솔은 log() 가 이미 출력
        except KeyboardInterrupt:
            pass

    capture.stop()
    print("\n종료했습니다.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
