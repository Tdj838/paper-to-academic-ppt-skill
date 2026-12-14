#!/usr/bin/env python3
"""Render a built .pptx to PDF and per-page PNG previews (best effort).

Preference order:
  1. LibreOffice headless (soffice) -> PDF, then poppler pdftoppm -> PNG,
     or PyMuPDF (fitz) -> PNG.
  2. If no local renderer is available, exit with a clear status telling the
     caller to use the office-renderer tool and copy results back.

This script never claims a render succeeded unless the output files exist and
are non-empty.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def _run(cmd, timeout=180):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except FileNotFoundError:
        return None, b"", b"not found"
    except Exception as e:  # noqa: BLE001
        return -1, b"", str(e).encode()


def _find_soffice():
    for name in ("soffice", "libreoffice"):
        p = shutil.which(name)
        if p:
            return p
    return None


def _png_from_pdf(pdf_path, out_dir):
    pngs = []
    # try poppler
    code, _o, _e = _run(["pdftoppm", "-png", "-r", "120", pdf_path,
                         os.path.join(out_dir, "page")])
    if code == 0:
        pngs = sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir)
                      if f.startswith("page") and f.endswith(".png"))
        return pngs
    # try PyMuPDF
    try:
        import fitz
        doc = fitz.open(pdf_path)
        for i in range(len(doc)):
            pix = doc[i].get_pixmap(dpi=120)
            p = os.path.join(out_dir, "page-%d.png" % (i + 1))
            pix.save(p)
            pngs.append(p)
        doc.close()
    except Exception:  # noqa: BLE001
        pass
    return pngs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    if not os.path.exists(args.deck):
        print(json.dumps({"status": "failed", "detail": "deck missing"}))
        return 1

    pdf_path = os.path.join(args.out_dir, "deck.pdf")
    soffice = _find_soffice()
    pngs = []
    pdf_ok = False

    if soffice:
        code, _o, _e = _run([soffice, "--headless", "--convert-to", "pdf",
                             "--outdir", args.out_dir, args.deck], timeout=240)
        if code == 0 and os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
            pdf_ok = True
            pngs = _png_from_pdf(pdf_path, args.out_dir)

    result = {
        "status": "ok" if pdf_ok else "needs_office_renderer",
        "pdf": pdf_path if pdf_ok else None,
        "previews": pngs,
        "method": ("soffice" if soffice else None),
        "detail": ("" if pdf_ok else
                   "no local soffice/libreoffice; use the office-renderer "
                   "tool to convert %s to PDF and copy page PNGs into %s"
                   % (args.deck, args.out_dir)),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if pdf_ok else 2


if __name__ == "__main__":
    sys.exit(main())
