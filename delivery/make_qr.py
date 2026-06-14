"""Generate a QR code PNG pointing at the deployed Streamlit URL.

Usage:
  python delivery/make_qr.py https://your-app.streamlit.app

This script:
  1. writes delivery/qr_dashboard.png (the QR code itself)
  2. updates delivery/演示PPT.pptx slide 22 to embed the QR (re-run make_ppt.py)
"""
from __future__ import annotations

import sys
from pathlib import Path

import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import SolidFillColorMask


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "qr_dashboard.png"


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: python delivery/make_qr.py <deployed-url>")
        print("example: python delivery/make_qr.py https://rly0506-dashboard.streamlit.app")
        sys.exit(1)

    url = sys.argv[1].strip()
    if not url.startswith("http"):
        print("URL must start with http:// or https://")
        sys.exit(1)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=14,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(
        image_factory=StyledPilImage,
        color_mask=SolidFillColorMask(
            back_color=(255, 255, 255),
            front_color=(11, 95, 255),  # brand blue
        ),
    )
    img.save(str(OUT))
    print(f"saved {OUT}")
    print(f"  QR points to: {url}")
    print()
    print("Next: re-run `python delivery/make_ppt.py` to embed the QR into slide 22.")


if __name__ == "__main__":
    main()
