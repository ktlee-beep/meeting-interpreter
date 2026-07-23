#!/bin/bash
cd "$(dirname "$0")"
if [ ! -d ".venv" ]; then
  echo "============================================"
  echo " 처음 실행입니다. 환경을 준비합니다."
  echo " (인터넷 필요, 몇 분 소요)"
  echo "============================================"
  python3 -m venv .venv
  source .venv/bin/activate
  pip install --upgrade pip
  pip install -r requirements.txt
else
  source .venv/bin/activate
fi
python app.py
