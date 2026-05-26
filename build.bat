@echo off
setlocal
cd /d "%~dp0"

echo Installing dependencies...
py -3 -m pip install -r requirements.txt -q

echo Building single-file executable...
py -3 -m PyInstaller ^
  --noconfirm ^
  --onefile ^
  --windowed ^
  --name TelegramPhoneVerify ^
  --icon assets\app_icon.ico ^
  --add-data "assets\app_icon.ico;assets" ^
  --collect-all customtkinter ^
  --hidden-import telethon ^
  --hidden-import phonenumbers ^
  main.py

echo.
echo Done: dist\TelegramPhoneVerify.exe
pause
