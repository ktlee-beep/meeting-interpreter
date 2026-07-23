"""
Smooth-Free GUI — 창에서 장치 고르고 시작 버튼만 누르면 되는 실시간 번역기.
config.py 편집이나 터미널 명령이 필요 없습니다.
"""
import math
import queue
import threading
import tkinter as tk
from tkinter import ttk

import config

# 번역 대상 언어 선택지 (표시이름, 코드)
TARGET_CHOICES = [
    ("한국어", "ko"), ("영어 English", "en"), ("일본어 日本語", "ja"),
    ("중국어 中文", "zh"), ("스페인어", "es"), ("프랑스어", "fr"),
    ("독일어", "de"), ("러시아어", "ru"),
]
MODEL_CHOICES = ["tiny (가장 빠름)", "base", "small (권장)", "medium (정확·느림)"]

LEVEL_W, LEVEL_H = 320, 14


def _level_to_fraction(level: float) -> float:
    """RMS(0~1) 를 사람 귀 기준 dB 스케일로 변환해 미터 채움 비율(0~1)로."""
    db = 20 * math.log10(max(level, 1e-6))
    lo, hi = -55.0, -6.0
    return max(0.0, min(1.0, (db - lo) / (hi - lo)))


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Smooth-Free · 실시간 미팅 번역기")
        self.root.geometry("760x560")
        self.root.configure(bg="#161616")

        self.result_q: "queue.Queue" = queue.Queue()
        self.running = False
        self.capture = None
        self.worker_stop = threading.Event()
        self._preview = None  # 시작 전 마이크 레벨만 보여주는 가벼운 프리뷰 스트림

        self._build_ui()
        self._load_devices()
        self._restart_preview()
        self._poll()
        self._poll_level()

    # ── UI 구성 ────────────────────────────────────────────────
    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        top = tk.Frame(self.root, bg="#161616")
        top.pack(fill="x", padx=16, pady=12)

        tk.Label(top, text="입력 장치", fg="#cccccc", bg="#161616").grid(row=0, column=0, sticky="w")
        self.device_cb = ttk.Combobox(top, state="readonly", width=48)
        self.device_cb.grid(row=1, column=0, columnspan=2, sticky="we", pady=(2, 8))
        self.device_cb.bind("<<ComboboxSelected>>", lambda e: self._restart_preview())

        levelrow = tk.Frame(top, bg="#161616")
        levelrow.grid(row=2, column=0, columnspan=2, sticky="we", pady=(0, 8))
        tk.Label(levelrow, text="마이크 레벨", fg="#cccccc", bg="#161616").pack(side="left")
        self.level_canvas = tk.Canvas(
            levelrow, width=LEVEL_W, height=LEVEL_H, bg="#0d0d0d", highlightthickness=0
        )
        self.level_canvas.pack(side="left", padx=8)
        self.level_bar = self.level_canvas.create_rectangle(0, 0, 0, LEVEL_H, fill="#2ecc71", width=0)
        self.level_hint = tk.Label(levelrow, text="말을 해 보세요 →", fg="#666666", bg="#161616")
        self.level_hint.pack(side="left")

        tk.Label(top, text="모델", fg="#cccccc", bg="#161616").grid(row=3, column=0, sticky="w")
        self.model_cb = ttk.Combobox(top, state="readonly", values=MODEL_CHOICES, width=22)
        self.model_cb.current(2)
        self.model_cb.grid(row=4, column=0, sticky="w", pady=(2, 8))

        tk.Label(top, text="번역 대상", fg="#cccccc", bg="#161616").grid(row=3, column=1, sticky="w")
        self.target_cb = ttk.Combobox(
            top, state="readonly", values=[c[0] for c in TARGET_CHOICES], width=22
        )
        self.target_cb.current(0)
        self.target_cb.grid(row=4, column=1, sticky="w", pady=(2, 8))

        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=1)

        btnrow = tk.Frame(self.root, bg="#161616")
        btnrow.pack(fill="x", padx=16)
        self.start_btn = tk.Button(
            btnrow, text="▶  시작", command=self.toggle, bg="#2f6df6", fg="white",
            font=("Helvetica", 12, "bold"), relief="flat", padx=24, pady=8, cursor="hand2",
        )
        self.start_btn.pack(side="left")
        self.refresh_btn = tk.Button(
            btnrow, text="장치 새로고침", command=self._refresh_devices, bg="#333333",
            fg="#dddddd", relief="flat", padx=12, pady=8, cursor="hand2",
        )
        self.refresh_btn.pack(side="left", padx=8)
        self.status = tk.Label(btnrow, text="대기 중", fg="#9aa0a6", bg="#161616")
        self.status.pack(side="left", padx=12)

        # 결과 표시 영역
        wrap = tk.Frame(self.root, bg="#0d0d0d")
        wrap.pack(fill="both", expand=True, padx=16, pady=12)
        self.text = tk.Text(
            wrap, bg="#0d0d0d", fg="#ffffff", insertbackground="#ffffff",
            font=("Helvetica", 14), wrap="word", relief="flat", padx=12, pady=12,
        )
        self.text.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(wrap, command=self.text.yview)
        sb.pack(side="right", fill="y")
        self.text.config(yscrollcommand=sb.set)
        self.text.tag_config("src", foreground="#9aa0a6")
        self.text.tag_config("dst", foreground="#ffffff", font=("Helvetica", 15, "bold"))
        self.text.config(state="disabled")

    def _load_devices(self):
        try:
            import sounddevice as sd
        except Exception as e:
            self.status.config(text=f"오디오 로드 실패: {e}", fg="#e06c6c")
            return
        self._devices = []  # (label, index)
        for idx, dev in enumerate(sd.query_devices()):
            if dev["max_input_channels"] > 0:
                try:
                    host = sd.query_hostapis(dev["hostapi"])["name"]
                except Exception:
                    host = ""
                self._devices.append((f"[{idx}] {dev['name']} · {host}", idx))
        labels = ["기본 장치 (마이크)"] + [d[0] for d in self._devices]
        self.device_cb["values"] = labels
        self.device_cb.current(0)
        self.status.config(text=f"장치 {len(self._devices)}개 인식됨", fg="#9aa0a6")

    def _refresh_devices(self):
        self._load_devices()
        self._restart_preview()

    # ── 마이크 레벨 프리뷰 (시작 전에도 마이크 동작 확인용) ──────────
    def _restart_preview(self):
        if self.running:
            return  # 실제 캡처가 장치를 이미 쓰는 중 — 프리뷰 스트림 금지
        if self._preview is not None:
            self._preview.stop()
            self._preview = None
        try:
            from audio_capture import LevelMonitor
        except Exception:
            return
        sel = self.device_cb.current()
        device = None if sel <= 0 else self._devices[sel - 1][1]
        try:
            self._preview = LevelMonitor(device=device)
            self._preview.start()
        except Exception as e:
            self._preview = None
            self.status.config(text=f"마이크 프리뷰 실패: {e}", fg="#e06c6c")

    def _poll_level(self):
        source = self.capture if self.running else self._preview
        level = source.level if source is not None else 0.0
        frac = _level_to_fraction(level)
        width = int(LEVEL_W * frac)
        if frac < 0.5:
            color = "#2ecc71"
        elif frac < 0.8:
            color = "#e0b050"
        else:
            color = "#e06c6c"
        self.level_canvas.coords(self.level_bar, 0, 0, width, LEVEL_H)
        self.level_canvas.itemconfig(self.level_bar, fill=color)
        self.root.after(50, self._poll_level)

    # ── 시작/정지 ──────────────────────────────────────────────
    def toggle(self):
        if self.running:
            self.stop()
        else:
            self.start()

    def start(self):
        # 선택값을 config 에 반영
        sel = self.device_cb.current()
        config.INPUT_DEVICE = None if sel <= 0 else self._devices[sel - 1][1]
        config.WHISPER_MODEL = ["tiny", "base", "small", "medium"][self.model_cb.current()]
        config.TARGET_LANGUAGE = TARGET_CHOICES[self.target_cb.current()][1]

        self.start_btn.config(text="■  정지", bg="#c0392b")
        self._set_controls("disabled")
        self.status.config(text="모델 로딩 중... (첫 실행은 다운로드로 시간이 걸립니다)", fg="#e0b050")
        self.worker_stop.clear()
        threading.Thread(target=self._startup, daemon=True).start()

    def _startup(self):
        """모델 로딩 + 스레드 기동 (UI 안 멈추게 백그라운드에서)."""
        try:
            from audio_capture import AudioCapture
            from segmenter import Segmenter
            from transcriber import Transcriber
            from translator import Translator

            self._transcriber = Transcriber()
            self._translator = Translator()
            if self._preview is not None:
                self._preview.stop()
                self._preview = None
            self.capture = AudioCapture()
            self._segmenter = Segmenter()
            self._utt_q: "queue.Queue" = queue.Queue()

            self.capture.start()
            threading.Thread(target=self._capture_loop, daemon=True).start()
            threading.Thread(target=self._worker_loop, daemon=True).start()
            self.running = True
            self.root.after(0, lambda: self.status.config(text="● 듣는 중", fg="#4caf50"))
        except Exception as e:
            self.root.after(0, lambda: self._fail(str(e)))

    def _fail(self, msg):
        self.status.config(text=f"오류: {msg}", fg="#e06c6c")
        self.start_btn.config(text="▶  시작", bg="#2f6df6")
        self._set_controls("readonly")

    def _capture_loop(self):
        for frame in self.capture.frames():
            if self.worker_stop.is_set():
                break
            utt = self._segmenter.push(frame)
            if utt is not None:
                self._utt_q.put(utt)

    def _worker_loop(self):
        while not self.worker_stop.is_set():
            try:
                pcm = self._utt_q.get(timeout=0.5)
            except queue.Empty:
                continue
            text, lang = self._transcriber.transcribe(pcm)
            if not text:
                continue
            translated = self._translator.translate(text, lang)
            self.result_q.put((f"[{lang}] {text}", translated or ""))

    def stop(self):
        self.worker_stop.set()
        self.running = False
        if self.capture:
            try:
                self.capture.stop()
            except Exception:
                pass
        self.start_btn.config(text="▶  시작", bg="#2f6df6")
        self._set_controls("readonly")
        self.status.config(text="정지됨", fg="#9aa0a6")
        self._restart_preview()

    def _set_controls(self, state):
        for cb in (self.device_cb, self.model_cb, self.target_cb):
            cb.config(state=state)
        self.refresh_btn.config(state="disabled" if state == "disabled" else "normal")

    # ── 결과 폴링 ──────────────────────────────────────────────
    def _poll(self):
        updated = False
        try:
            while True:
                src, dst = self.result_q.get_nowait()
                self.text.config(state="normal")
                self.text.insert("end", src + "\n", "src")
                if dst:
                    self.text.insert("end", "  → " + dst + "\n\n", "dst")
                else:
                    self.text.insert("end", "\n")
                self.text.config(state="disabled")
                updated = True
        except queue.Empty:
            pass
        if updated:
            self.text.see("end")
        self.root.after(120, self._poll)

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.worker_stop.set()
        if self.capture:
            try:
                self.capture.stop()
            except Exception:
                pass
        if self._preview:
            self._preview.stop()
        self.root.destroy()


if __name__ == "__main__":
    App().run()
