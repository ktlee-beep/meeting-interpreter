#!/bin/bash
cd "$(dirname "$0")"
echo "Smooth-Free 단독 앱 빌드..."
if [ ! -d ".venv" ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean SmoothFree.spec
echo ""
echo "완료: dist/SmoothFree/SmoothFree (실행파일). 폴더 전체를 함께 옮기세요."
