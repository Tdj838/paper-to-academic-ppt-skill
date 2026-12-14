#!/usr/bin/env python3
"""Extract a page-anchored text digest from a research paper PDF.

Pure-stdlib preferred; opportunistically uses PyMuPDF (fitz) / pdfplumber /
pypdf when present, and degrades gracefully.  The digest is the factual basis
for narrative extraction and for the page-level evidence map; it never
fabricates text or captions.

Output JSON:
  {"method": "fitz|pdfplumber|pypdf|textfile|none",
   "total_pages": N, "pages": [ {page, text, headings[], figures[],
   tables[], equations[]} ]}
  plus a readable paper_digest.md alongside.

Exit codes: 0 ok; 2 no PDF found / no text layer available (caller should use
the pdf-text-tool, pdf-render-tool or ocr-tool tools and retry with --text-file).
"""
import argparse
import json
import os
import re
import sys

_FIG_RE = re.compile(r"\b(?:fig(?:ure)?|figs?)[.]?\s*(\d{1,3}[a-z]?)", re.I)
_TABLE_RE = re.compile(r"\btable[s]?\s*(\d{1,3}[a-z]?)", re.I)
_EQ_RE = re.compile(r"\beq(?:uation)?[s]?[.]?\s*(?:\((\d+(?:\.\d+)?)\)|(\d+(?:\.\d+)?))", re.I)
_HEADING_RE = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+([A-Z][^\n]{1,80})\s*$")


def _detect(text):
    figures = []
    tables = []
    equations = []
    for m in _FIG_RE.finditer(text):
        figures.append({"label": m.group(0).strip(), "number": m.group(1),
                        "context": text[max(0, m.start()-60):m.end()+120].strip()})
    for m in _TABLE_RE.finditer(text):
        tables.append({"label": m.group(0).strip(), "number": m.group(1),
                       "context": text[max(0, m.start()-60):m.end()+120].strip()})
    for m in _EQ_RE.finditer(text):
        num = m.group(1) or m.group(2)
        equations.append({"label": m.group(0).strip(), "number": num,
                          "context": text[max(0, m.start()-60):m.end()+120].strip()})
    headings = []
    for line in text.splitlines():
        hm = _HEADING_RE.match(line)
        if hm:
            headings.append({"number": hm.group(1), "title": hm.group(2).strip()})
    return figures, tables, equations, headings


def _extract_fitz(pdf_path):
    import fitz  # PyMuPDF
    doc = fitz.open(pdf_path)
    pages = []
    for i in range(len(doc)):
        page = doc[i]
        text = page.get_text("text") or ""
        f, t, e, h = _detect(text)
        pages.append({"page": i + 1, "text": text, "headings": h,
                      "figures": f, "tables": t, "equations": e})
    doc.close()
    return pages


def _extract_pdfplumber(pdf_path):
    import pdfplumber
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            f, t, e, h = _detect(text)
            pages.append({"page": i + 1, "text": text, "headings": h,
                          "figures": f, "tables": t, "equations": e})
    return pages


def _extract_pypdf(pdf_path):
    from pypdf import PdfReader
    reader = PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        f, t, e, h = _detect(text)
        pages.append({"page": i + 1, "text": text, "headings": h,
                      "figures": f, "tables": t, "equations": e})
    return pages


def _extract_textfile(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fp:
        text = fp.read()
    pages = []
    # split by form-feed page breaks if present, else one logical "page"
    chunks = re.split(r"\f", text)
    for i, chunk in enumerate(chunks):
        if not chunk.strip():
            continue
        f, t, e, h = _detect(chunk)
        pages.append({"page": i + 1, "text": chunk, "headings": h,
                      "figures": f, "tables": t, "equations": e})
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", help="path to the paper PDF")
    ap.add_argument("--text-file", help="pre-extracted text file (skip PDF)")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    method = None
    pages = None
    error = None

    if args.text_file and os.path.exists(args.text_file):
        method = "textfile"
        pages = _extract_textfile(args.text_file)
    elif args.pdf and os.path.exists(args.pdf):
        for name, fn in (("fitz", _extract_fitz),
                         ("pdfplumber", _extract_pdfplumber),
                         ("pypdf", _extract_pypdf)):
            try:
                pages = fn(args.pdf)
                method = name
                break
            except ImportError:
                continue
            except Exception as e:  # noqa: BLE001
                error = "%s: %s" % (name, e)
                continue
    else:
        print(json.dumps({"status": "no_input",
                          "detail": "no --pdf and no --text-file"},
                         ensure_ascii=False))
        return 2

    if pages is None:
        # no text layer / no library: instruct the agent to use runtime tools
        msg = ("no Python PDF text extractor available%s. "
               "Use the pdf-text-tool (and pdf-render-tool / ocr-tool for "
               "scanned or image-heavy pages) to extract text, then re-run "
               "with --text-file /app/work/paper.txt."
               % (": " + error if error else ""))
        out = {"method": "none", "status": "needs_pdf_text_tool",
               "detail": msg, "pages": []}
        with open(os.path.join(args.out_dir, "paper_digest.json"), "w",
                  encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(json.dumps(out, ensure_ascii=False))
        return 2

    digest = {"method": method, "total_pages": len(pages), "pages": pages}
    json_path = os.path.join(args.out_dir, "paper_digest.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(digest, f, ensure_ascii=False, indent=2)

    # readable markdown digest
    md_lines = ["# Paper digest (%s, %d pages)" % (method, len(pages))]
    for p in pages:
        md_lines.append("\n## Page %d" % p["page"])
        for h in p.get("headings", []):
            md_lines.append("- [heading %s] %s" % (h["number"], h["title"]))
        for f in p.get("figures", []):
            md_lines.append("- [figure %s] %s" % (f["label"], f["context"]))
        for t in p.get("tables", []):
            md_lines.append("- [table %s] %s" % (t["label"], t["context"]))
        for e in p.get("equations", []):
            md_lines.append("- [equation %s] %s" % (e["label"], e["context"]))
        md_lines.append(p["text"])
    md_path = os.path.join(args.out_dir, "paper_digest.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(json.dumps({"status": "ok", "method": method,
                      "total_pages": len(pages),
                      "json": json_path, "md": md_path}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
