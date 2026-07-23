"""
Argos Translate 기반 완전 오프라인 번역.
감지된 소스 언어 -> TARGET_LANGUAGE 로 번역. 직접 언어쌍이 없으면 영어를 경유(pivot).
필요한 언어팩은 처음 만났을 때 자동 설치합니다.
"""
import config


class Translator:
    def __init__(self):
        self.target = config.TARGET_LANGUAGE
        self.backend = config.TRANSLATE_BACKEND
        self._installed_pairs = set()
        if self.backend == "argos":
            import argostranslate.package
            import argostranslate.translate

            self._pkg = argostranslate.package
            self._tr = argostranslate.translate
            print("[translate] Argos 언어 인덱스 갱신 중...")
            try:
                self._pkg.update_package_index()
            except Exception as e:
                print(f"[translate] 인덱스 갱신 실패(오프라인?): {e}")
            self._available = self._pkg.get_available_packages()

    # ── 언어팩 설치 ────────────────────────────────────────────
    def _ensure_pair(self, src, tgt):
        if (src, tgt) in self._installed_pairs:
            return True
        # 이미 설치된 언어쌍인지 Argos 실제 API로 확인
        langs = {l.code: l for l in self._tr.get_installed_languages()}
        if src in langs and tgt in langs and langs[src].get_translation(langs[tgt]):
            self._installed_pairs.add((src, tgt))
            return True
        for pkg in self._available:
            if pkg.from_code == src and pkg.to_code == tgt:
                print(f"[translate] 언어팩 설치: {src}->{tgt}")
                try:
                    self._pkg.install_from_path(pkg.download())
                    self._installed_pairs.add((src, tgt))
                    return True
                except Exception as e:
                    print(f"[translate] 설치 실패 {src}->{tgt}: {e}")
                    return False
        return False

    def translate(self, text: str, src_lang: str) -> str:
        if self.backend == "none" or not text:
            return ""
        if src_lang == self.target:
            return text  # 이미 목표 언어

        # 1) 직접 언어쌍
        if self._ensure_pair(src_lang, self.target):
            return self._do(text, src_lang, self.target)
        # 2) 영어 경유 (src->en->target)
        if src_lang != "en" and self.target != "en":
            ok1 = self._ensure_pair(src_lang, "en")
            ok2 = self._ensure_pair("en", self.target)
            if ok1 and ok2:
                mid = self._do(text, src_lang, "en")
                return self._do(mid, "en", self.target)
        return "[번역 언어팩 없음] " + text

    def _do(self, text, src, tgt):
        try:
            return self._tr.translate(text, src, tgt)
        except Exception as e:
            return f"[번역오류:{e}] {text}"
