"""Telegram Phone Verify — desktop entry point."""

import sys
from pathlib import Path

# Allow running as script or frozen exe
_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.ui.main_window import run_app  # noqa: E402


def main() -> None:
    run_app()


if __name__ == "__main__":
    main()
