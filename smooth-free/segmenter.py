"""
webrtcvad 로 침묵을 기준으로 발화 단위를 잘라냅니다.
연속된 30ms 프레임을 받아 -> 말이 시작되면 모으고, 침묵이 SILENCE_MS 이상이면
한 덩어리(utterance)로 방출합니다.
"""
import collections

from energy_vad import Vad

import config


class Segmenter:
    FRAME_MS = 30

    def __init__(self):
        self.vad = Vad(config.VAD_AGGRESSIVENESS)
        self.sample_rate = config.SAMPLE_RATE
        self.silence_frames = max(1, config.SILENCE_MS // self.FRAME_MS)
        self.min_frames = max(1, config.MIN_UTTERANCE_MS // self.FRAME_MS)
        # 발화 시작 판단용 슬라이딩 윈도우
        self._ring = collections.deque(maxlen=self.silence_frames)
        self._triggered = False
        self._voiced: list[bytes] = []

    def push(self, frame: bytes):
        """프레임 하나를 넣고, 발화가 완성되면 PCM bytes 를, 아니면 None 을 반환."""
        try:
            is_speech = self.vad.is_speech(frame, self.sample_rate)
        except Exception:
            return None  # 프레임 길이가 안 맞으면 스킵

        if not self._triggered:
            self._ring.append((frame, is_speech))
            num_voiced = sum(1 for _, s in self._ring if s)
            # 최근 윈도우의 다수가 음성이면 발화 시작
            if num_voiced > 0.6 * self._ring.maxlen:
                self._triggered = True
                self._voiced = [f for f, _ in self._ring]
                self._ring.clear()
            return None
        else:
            self._voiced.append(frame)
            self._ring.append((frame, is_speech))
            num_unvoiced = sum(1 for _, s in self._ring if not s)
            # 윈도우가 대부분 침묵이면 발화 종료
            if num_unvoiced > 0.9 * self._ring.maxlen:
                self._triggered = False
                utterance = b"".join(self._voiced)
                self._voiced = []
                self._ring.clear()
                if len(utterance) >= self.min_frames * len(frame):
                    return utterance
            return None
