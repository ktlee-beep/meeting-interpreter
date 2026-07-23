import http.server
import socketserver
import ssl
import json
import base64
import socket
import ipaddress
import datetime
import urllib.request
import urllib.parse
import urllib.error
import tempfile
import os
import threading
from pathlib import Path

PORT      = 8765
SAVE_DIR  = Path.home() / "Documents" / "통역저장"
BASE_DIR  = Path(__file__).parent
CERT_FILE = BASE_DIR / "cert.pem"
KEY_FILE  = BASE_DIR / "key.pem"

# ── Whisper 초기화 ─────────────────────────────────────────────
_whisper      = None
WHISPER_OK    = False
_whisper_lock = threading.Lock()

def _load_whisper():
    global _whisper, WHISPER_OK
    try:
        from faster_whisper import WhisperModel
        print("  Whisper 모델 로드 중... (최초 실행 시 다운로드 약 140MB)")
        _whisper  = WhisperModel("small", device="cpu", compute_type="int8")
        WHISPER_OK = True
        print("  Whisper 준비 완료 ✓")
    except ImportError:
        print("  ※ Whisper 미설치: pip install faster-whisper")
    except Exception as e:
        print(f"  ※ Whisper 로드 실패: {e}")

threading.Thread(target=_load_whisper, daemon=True).start()

# ── 교차 검증 ─────────────────────────────────────────────────
def cross_validate(whisper_text, speech_texts):
    """Whisper 결과와 Web Speech API 결과를 비교해 상태 반환"""
    wt = whisper_text.strip()
    if not wt:
        return 'none'
    combined = ' '.join(speech_texts).lower()
    if not combined:
        return 'supplement'   # Speech 아무것도 못 잡음 → 보완
    w_words = set(wt.lower().split())
    s_words = set(combined.split())
    if not w_words:
        return 'none'
    missing = len(w_words - s_words) / len(w_words)
    if missing > 0.45:
        return 'supplement'   # 45% 이상 새 내용 → 보완
    return 'confirmed'        # 비슷 → 확인됨

# ── 자체 서명 인증서 자동 생성 ─────────────────────────────────
def generate_cert():
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    ips = [ipaddress.IPv4Address("127.0.0.1")]
    try:
        local_ip = get_local_ip()
        ips.append(ipaddress.IPv4Address(local_ip))
    except Exception:
        pass

    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, u"LocalMeetingInterpreter")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.utcnow())
        .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=3650))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip) for ip in ips]),
            critical=False
        )
        .sign(key, hashes.SHA256())
    )

    CERT_FILE.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    KEY_FILE.write_bytes(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()
    ))
    print("  인증서 생성 완료")

# ── 로컬 IP 조회 ───────────────────────────────────────────────
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "192.168.x.x"

# ── HTTP 핸들러 ────────────────────────────────────────────────
class Handler(http.server.SimpleHTTPRequestHandler):

    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

    def do_OPTIONS(self):
        self._set_cors()
        self.end_headers()

    def do_POST(self):

        # ── (예약) 서버측 번역 — 현재 미사용, 클라이언트에서 직접 처리 ─
        if self.path == '/translate':
            self._json({'ok': False, 'error': 'use_client_api'}, 404)

        # ── Whisper 교차 검증 ────────────────────────────────
        elif self.path == '/verify':
            if not WHISPER_OK:
                self._json({'ok': False, 'whisper': False})
                return
            try:
                length      = int(self.headers.get('Content-Length', 0))
                data        = json.loads(self.rfile.read(length).decode('utf-8'))
                audio_bytes = base64.b64decode(data['audio'])
                speech_texts= data.get('speechTexts', [])
                lang_hint   = data.get('lang')   # 'ko' | 'en' | 'ja' | None

                # 임시 WAV 파일로 저장
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                    f.write(audio_bytes)
                    tmp = f.name

                if not _whisper_lock.acquire(blocking=False):
                    os.unlink(tmp)
                    self._json({'ok': True, 'busy': True, 'status': 'none'})
                    return

                try:
                    lang_arg = lang_hint if lang_hint in ('ko','en','ja') else None
                    segments, info = _whisper.transcribe(
                        tmp,
                        language   = lang_arg,
                        beam_size  = 5,
                        vad_filter = True,
                    )
                    whisper_text = ' '.join(s.text.strip() for s in segments).strip()
                    detected     = info.language
                finally:
                    _whisper_lock.release()
                    os.unlink(tmp)

                status = cross_validate(whisper_text, speech_texts)
                self._json({
                    'ok':     True,
                    'status': status,
                    'text':   whisper_text,
                    'lang':   detected,
                })
                if status == 'supplement':
                    print(f"  [Whisper 보완] ({detected}) {whisper_text[:60]}")

            except Exception as e:
                self._json({'ok': False, 'error': str(e)}, 500)

        # ── 파일 저장 ────────────────────────────────────────
        elif self.path == '/save':
            try:
                length    = int(self.headers.get('Content-Length', 0))
                body      = self.rfile.read(length)
                data      = json.loads(body.decode('utf-8'))
                filename  = data['filename']
                content   = data['content']
                is_binary = data.get('binary', False)
                is_append = data.get('append', False)

                SAVE_DIR.mkdir(parents=True, exist_ok=True)
                filepath = SAVE_DIR / filename

                if is_binary:
                    with open(filepath, 'wb') as f:
                        f.write(base64.b64decode(content))
                elif is_append:
                    with open(filepath, 'a', encoding='utf-8-sig') as f:
                        f.write(content)
                else:
                    with open(filepath, 'w', encoding='utf-8-sig') as f:
                        f.write(content)

                print(f"  저장완료: {filepath}")
                self._json({'ok': True, 'path': str(filepath)})

            except Exception as e:
                print(f"  저장오류: {e}")
                self._json({'ok': False, 'error': str(e)}, 500)
        else:
            self.send_error(404)

    def _set_cors(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', len(body))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if self.path in ('/translate', '/verify'):
            print(f"  [{self.path}] {fmt % args}")


# ── 메인 ──────────────────────────────────────────────────────
if __name__ == '__main__':

    if not CERT_FILE.exists() or not KEY_FILE.exists():
        print("  인증서 생성 중...")
        generate_cert()

    local_ip = get_local_ip()

    print()
    print("=" * 56)
    print("  실시간 회의 통역기 서버 시작")
    print("=" * 56)
    print(f"  PC:     https://localhost:{PORT}/interpreter.html")
    print(f"  모바일: https://{local_ip}:{PORT}/interpreter.html")
    print(f"  저장:   {SAVE_DIR}")
    print("=" * 56)
    print()
    print("  ※ Chrome 보안 경고시: '고급' -> '안전하지 않음으로 이동'")
    print("  ※ 창을 닫으면 서버가 종료됩니다.")
    print()

    socketserver.TCPServer.allow_reuse_address = True
    class ThreadingServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
        daemon_threads = True
    with ThreadingServer(("", PORT), Handler) as httpd:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(CERT_FILE), str(KEY_FILE))
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        httpd.serve_forever()
