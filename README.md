# Telegram Phone Verify

Desktop app (Python) to check whether phone numbers are registered on Telegram. Dark UI styled like Telegram. Builds to a single `.exe` with PyInstaller.

## Requirements

- Windows 10/11 (build script targets `.exe`; the app runs on any OS with Python)
- Python 3.10+
- A [Telegram API application](https://my.telegram.org/apps) (`api_id` + `api_hash`)
- Your own Telegram account (one-time login; used for `contacts.importContacts`)

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

1. **API Settings** — enter `api_id` and `api_hash` from [my.telegram.org](https://my.telegram.org/apps).
2. **Account** — sign in with your phone (Telegram sends a login code).
3. Paste numbers (one per line, international `+` format) and click **Start verification**.

Results:

| Status | Meaning |
|--------|---------|
| On Telegram | Number has a Telegram account |
| Not on Telegram | No account for that number |
| Error | Invalid format, flood limit, or API issue |

## Build single `.exe`

```bat
build.bat
```

Output: `dist\TelegramPhoneVerify.exe` (uses custom icon in `assets\app_icon.ico`).

To replace the icon: edit `assets\app_icon.png`, then run `py -3 tools\make_icon.py` and rebuild.

On first run, place `config.json` next to the exe (created automatically after you save API settings). Session data is stored in `data\` beside the exe.

## Notes

- Telegram removed `auth.checkPhone`; verification uses **import contacts** while logged in. Test contacts are removed from your address book after each batch when possible.
- Respect Telegram [Terms of Service](https://telegram.org/tos) and rate limits. Large lists may trigger flood waits.
- Do not share your `api_hash` or session files.

## Project layout

```
main.py              # Entry point
app/
  checker.py         # Telethon verification logic
  config.py          # API credentials & session paths
  phone_utils.py     # E.164 parsing
  theme.py           # Telegram dark colors
  ui/main_window.py  # Desktop UI
build.bat            # PyInstaller one-file build
```
