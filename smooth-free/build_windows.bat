@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Smooth-Free 빌드
echo ============================================================
echo  Smooth-Free 단독 실행파일(.exe) 빌드
echo  (Python 없이도 도는 프로그램을 만듭니다)
echo ============================================================
echo.

REM 1) 가상환경 준비
if not exist ".venv" (
  echo [1/3] 가상환경 생성...
  python -m venv .venv
)
call .venv\Scripts\activate.bat

REM 2) 의존성 + PyInstaller 설치
echo [2/3] 필요한 패키지 설치 중... (처음엔 몇 분 소요)
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
pip install pyinstaller
echo.

REM 3) 스펙 파일로 빌드 (숨은 바이너리 자동 수집)
echo [3/3] exe 빌드 중... (수 분 소요, 기다려주세요)
pyinstaller --noconfirm --clean SmoothFree.spec

echo.
if exist "dist\SmoothFree\SmoothFree.exe" (
  echo ============================================================
  echo  빌드 성공!
  echo  실행: dist\SmoothFree\SmoothFree.exe  더블클릭
  echo  ※ dist\SmoothFree 폴더 전체를 함께 옮겨야 동작합니다.
  echo  ※ 첫 실행 때만 모델 다운로드로 인터넷이 필요합니다.
  echo ============================================================
) else (
  echo [실패] 빌드가 완료되지 않았습니다. 위 메시지를 확인하세요.
)
pause
