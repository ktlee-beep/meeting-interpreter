"""
faster-whisper 로 PCM 발화를 텍스트로 전사. 언어 자동감지 지원(다국어).
"""
import numpy as np

import config


class Transcriber:
    def __init__(self):
        from faster_whisper import WhisperModel  # 지연 import (첫 실행 시 모델 다운로드)

        device, compute_type = self._resolve_device()
        print(f"[whisper] 모델 로딩: {config.WHISPER_MODEL} (device={device})")
        self.model = WhisperModel(
            config.WHISPER_MODEL, device=device, compute_type=compute_type
        )
        print("[whisper] 준비 완료")

    @staticmethod
    def _resolve_device():
        want = config.DEVICE
        if want == "cuda":
            return "cuda", "float16"
        if want == "cpu":
            return "cpu", "int8"
        # auto: cuda 사용 가능하면 cuda
        try:
            import ctranslate2

            if ctranslate2.get_cuda_device_count() > 0:
                return "cuda", "float16"
        except Exception:
            pass
        return "cpu", "int8"

    def transcribe(self, pcm_bytes: bytes):
        """PCM(int16) -> (텍스트, 감지언어). 빈 결과면 ('', None)."""
        audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        segments, info = self.model.transcribe(
            audio,
            language=config.SOURCE_LANGUAGE,  # None = 자동감지
            beam_size=1,                      # 실시간 위해 탐욕적 디코딩
            vad_filter=False,                 # 이미 segmenter 가 잘라줌
        )
        text = " ".join(s.text.strip() for s in segments).strip()
        return text, info.language
