#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

python -m pip install -r requirements.txt -q

python -m PyInstaller \
  --noconfirm \
  --onefile \
  --windowed \
  --name TelegramPhoneVerify \
  --icon assets/app_icon.ico \
  --add-data "assets/app_icon.ico:assets" \
  --collect-all customtkinter \
  --hidden-import telethon \
  --hidden-import phonenumbers \
  main.py

echo "Built: dist/TelegramPhoneVerify.exe (on Windows) or dist/TelegramPhoneVerify"
