"""
webrtcvad 대체용 순수 파이썬 에너지 기반 VAD.
webrtcvad는 C 확장이라 컴파일러(MSVC Build Tools)가 없으면 설치가 안 되고
Python 3.14용 사전빌드 wheel도 아직 없어서, numpy RMS 임계값 방식으로 대체했다.
webrtcvad.Vad와 동일한 인터페이스(Vad(aggressiveness).is_speech(frame, sample_rate))를 제공하므로
segmenter.py 쪽 로직은 그대로 사용 가능하다.
"""
import numpy as np

# aggressiveness(0~3)가 높을수록 노이즈 바닥 대비 더 큰 에너지만 음성으로 인정
_THRESHOLD_RATIO = {0: 1.5, 1: 2.0, 2: 2.8, 3: 4.0}


class Vad:
    def __init__(self, aggressiveness: int = 2):
        self._ratio = _THRESHOLD_RATIO.get(aggressiveness, 2.8)
        self._noise_floor = 50.0  # 무음 RMS 초기 추정치

    def is_speech(self, frame: bytes, sample_rate: int) -> bool:
        samples = np.frombuffer(frame, dtype=np.int16)
        if samples.size == 0:
            return False
        rms = float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))
        is_voiced = rms > self._noise_floor * self._ratio
        if not is_voiced:
            # 무음 구간의 에너지로만 노이즈 바닥을 천천히 갱신 (발화에 오염되지 않도록)
            self._noise_floor = 0.95 * self._noise_floor + 0.05 * rms
        return is_voiced
