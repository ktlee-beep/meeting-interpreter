"""
항상 위에 뜨는 반투명 자막창. 원문 + 번역을 실시간 갱신.
tkinter 는 메인 스레드에서만 안전하므로, 결과는 큐로 받아 .after 로 폴링합니다.
"""
import queue
import tkinter as tk

import config


class Overlay:
    def __init__(self, result_queue: "queue.Queue"):
        self.q = result_queue
        self.root = tk.Tk()
        self.root.title("Smooth-Free")
        self.root.attributes("-topmost", True)
        try:
            self.root.attributes("-alpha", 0.9)
        except tk.TclError:
            pass
        self.root.configure(bg="#111111")
        self.root.geometry("900x220+200+120")

        self.src_var = tk.StringVar(value="듣는 중...")
        self.dst_var = tk.StringVar(value="")

        tk.Label(
            self.root, textvariable=self.src_var, fg="#9aa0a6", bg="#111111",
            font=("Helvetica", config.FONT_SIZE - 4), wraplength=860, justify="left",
        ).pack(fill="x", padx=16, pady=(16, 4))

        tk.Label(
            self.root, textvariable=self.dst_var, fg="#ffffff", bg="#111111",
            font=("Helvetica", config.FONT_SIZE, "bold"), wraplength=860, justify="left",
        ).pack(fill="x", padx=16, pady=(4, 16))

        # 드래그로 창 이동
        for w in (self.root,):
            w.bind("<Button-1>", self._start_move)
            w.bind("<B1-Motion>", self._on_move)
        self._poll()

    def _start_move(self, e):
        self._ox, self._oy = e.x, e.y

    def _on_move(self, e):
        x = self.root.winfo_x() + e.x - self._ox
        y = self.root.winfo_y() + e.y - self._oy
        self.root.geometry(f"+{x}+{y}")

    def _poll(self):
        try:
            while True:
                src, dst = self.q.get_nowait()
                if src:
                    self.src_var.set(src)
                self.dst_var.set(dst)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def run(self):
        self.root.mainloop()
