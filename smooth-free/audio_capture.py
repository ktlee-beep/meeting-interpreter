"""
시스템/마이크 오디오를 16kHz mono 16-bit PCM 프레임으로 흘려보냅니다.
sounddevice 로 크로스플랫폼 캡처. loopback 장치를 고르면 '내가 듣는 소리'를 잡습니다.
"""
import queue
import sys

import numpy as np
import sounddevice as sd

import config


def list_devices():
    """입력 가능한 오디오 장치 목록 출력 (loopback/monitor 장치 인덱스 찾기용)."""
    print("사용 가능한 오디오 장치 (INPUT_DEVICE 에 인덱스를 넣으세요):\n")
    for idx, dev in enumerate(sd.query_devices()):
        if dev["max_input_channels"] > 0:
            host = sd.query_hostapis(dev["hostapi"])["name"]
            print(f"  [{idx:2d}] {dev['name']}  ({host})")
    print(
        "\nTip: '내가 듣는 소리(상대방 목소리)'를 잡으려면\n"
        "  - Windows: 'Stereo Mix' 또는 VB-CABLE / WASAPI loopback 장치\n"
        "  - macOS  : BlackHole 등 가상 오디오 장치\n"
        "  - Linux  : '...monitor' 로 끝나는 PulseAudio 장치\n"
        "를 선택하세요. 아무것도 안 넣으면 기본 마이크가 잡힙니다."
    )


class AudioCapture:
    """오디오 프레임을 큐로 공급하는 캡처 스트림."""

    # webrtcvad 는 10/20/30ms 프레임만 허용 → 30ms 사용
    FRAME_MS = 30

    def __init__(self):
        self.sample_rate = config.SAMPLE_RATE
        self.frame_len = int(self.sample_rate * self.FRAME_MS / 1000)  # 480 samples
        self.q: "queue.Queue[bytes]" = queue.Queue()
        self._stream = None
        self.level = 0.0  # 최근 프레임 RMS(0~1) — GUI 마이크 레벨미터용

    def _callback(self, indata, frames, time_info, status):
        if status:
            print(f"[audio] {status}", file=sys.stderr)
        clipped = np.clip(indata[:, 0], -1.0, 1.0)
        self.level = float(np.sqrt(np.mean(clipped.astype(np.float64) ** 2)))
        # float32 [-1,1] → int16 PCM bytes
        pcm = (clipped * 32767).astype(np.int16)
        self.q.put(pcm.tobytes())

    def start(self):
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self.frame_len,
            device=config.INPUT_DEVICE,
            callback=self._callback,
        )
        self._stream.start()
        dev = config.INPUT_DEVICE if config.INPUT_DEVICE is not None else "기본 장치"
        print(f"[audio] 캡처 시작 (device={dev}, {self.sample_rate}Hz)")

    def frames(self):
        """30ms PCM 프레임을 순서대로 yield (blocking)."""
        while True:
            yield self.q.get()

    def stop(self):
        if self._stream:
            self._stream.stop()
            self._stream.close()


class LevelMonitor:
    """Whisper/VAD 없이 RMS 레벨만 추적하는 가벼운 프리뷰 스트림.
    '시작' 버튼(모델 로딩) 전에도 마이크가 실제로 소리를 잡는지 GUI에서 확인할 수 있게 한다."""

    def __init__(self, device=None, sample_rate=None):
        self.sample_rate = sample_rate or config.SAMPLE_RATE
        self.device = device
        self.level = 0.0
        self._stream = None

    def _callback(self, indata, frames, time_info, status):
        clipped = np.clip(indata[:, 0], -1.0, 1.0)
        self.level = float(np.sqrt(np.mean(clipped.astype(np.float64) ** 2)))

    def start(self):
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=int(self.sample_rate * 0.05),
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()

    def stop(self):
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
