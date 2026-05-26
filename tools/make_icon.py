"""Regenerate assets/app_icon.ico from assets/app_icon.png."""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PNG = ROOT / "assets" / "app_icon.png"
ICO = ROOT / "assets" / "app_icon.ico"


def main() -> None:
    if not PNG.is_file():
        raise SystemExit(f"Missing {PNG}")

    img = Image.open(PNG).convert("RGBA")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side))

    sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save(ICO, format="ICO", sizes=sizes)
    print(f"Wrote {ICO}")


if __name__ == "__main__":
    main()
