@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Smooth-Free
if not exist ".venv" (
  echo ============================================
  echo  처음 실행입니다. 환경을 준비합니다.
  echo  (인터넷 필요, 몇 분 소요)
  echo ============================================
  python -m venv .venv
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip
  pip install -r requirements.txt
) else (
  call .venv\Scripts\activate.bat
)
python app.py
if errorlevel 1 pause
