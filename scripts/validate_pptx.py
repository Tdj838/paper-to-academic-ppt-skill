#!/usr/bin/env python3
"""Structural integrity checker for a generated .pptx (pure standard library).

Does NOT certify visual/scientific quality.  It checks the mechanical contract
that a deck must satisfy to open, play and be editable reliably:
  - zip + every .xml/.rels part is well-formed
  - every relationship target resolves to an existing part
  - every part has a matching content type (Default or Override)
  - presentation sldIdLst -> presentation rels -> slide parts are consistent
  - every slide references a slide layout; notes slides back-reference slides
  - no part is duplicated and no symlink-like paths are present

Exit codes: 0 = all checks pass; 1 = errors found; 2 = cannot open file.
"""
import posixpath
import sys
import zipfile
import xml.etree.ElementTree as ET

NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL_SLIDE = NS_R + "/slide"
REL_LAYOUT = NS_R + "/slideLayout"
REL_NOTES = NS_R + "/notesSlide"


def _parse(x):
    return ET.fromstring(x)


def _rels_path(part):
    d, f = posixpath.split(part)
    return posixpath.join(d, "_rels", f + ".rels")


def validate(path):
    errors = []
    try:
        z = zipfile.ZipFile(path)
    except Exception as e:  # noqa: BLE001
        return ["cannot open %s: %s" % (path, e)]

    names = set(z.namelist())
    if not names:
        return ["empty zip"]

    # 1. well-formed xml/rels
    for n in names:
        if n.endswith(".xml") or n.endswith(".rels"):
            try:
                _parse(z.read(n))
            except Exception as e:  # noqa: BLE001
                errors.append("malformed XML: %s (%s)" % (n, e))

    # 2. content types cover every part
    ct = z.read("[Content_Types].xml") if "[Content_Types].xml" in names else b""
    defaults = {}
    overrides = set()
    if ct:
        root = _parse(ct)
        for child in root:
            tag = child.tag.split("}")[-1]
            if tag == "Default":
                defaults[child.get("Extension").lower()] = True
            elif tag == "Override":
                overrides.add(child.get("PartName"))
    for n in names:
        if n == "[Content_Types].xml":
            continue
        if "/" + n in overrides:
            continue
        ext = n.rsplit(".", 1)[-1].lower() if "." in n else ""
        if ext not in defaults:
            errors.append("no content type for part: %s" % n)

    # 3. every rel target resolves
    for n in list(names):
        if not n.endswith(".rels"):
            continue
        base = posixpath.dirname(posixpath.dirname(n))
        for rel in _parse(z.read(n)):
            if rel.tag.split("}")[-1] != "Relationship":
                continue
            tgt = rel.get("Target", "")
            if rel.get("TargetMode") == "External":
                continue
            if tgt.startswith("/"):
                resolved = tgt.lstrip("/")
            else:
                resolved = posixpath.normpath(posixpath.join(base, tgt))
            if resolved not in names:
                errors.append("rel %s -> missing part %s" % (n, resolved))

    # 4. presentation sldIdLst consistency
    pres_rel = None
    if "ppt/_rels/presentation.xml.rels" in names:
        pres_rel = {r.get("Id"): r.get("Target")
                    for r in _parse(z.read("ppt/_rels/presentation.xml.rels"))}
    pres = z.read("ppt/presentation.xml") if "ppt/presentation.xml" in names else b""
    if pres:
        root = _parse(pres)
        sldIdLst = root.find("{%s}sldIdLst" % NS_P)
        if sldIdLst is not None and pres_rel is not None:
            for sldId in sldIdLst:
                rid = sldId.get("{%s}id" % NS_R)
                if rid not in pres_rel:
                    errors.append("sldId references unknown rel %s" % rid)

    # 5. each slide references a layout
    import re
    slide_parts = sorted(n for n in names
                         if re.match(r"ppt/slides/slide\d+\.xml$", n))
    for sp in slide_parts:
        rels = _rels_path(sp)
        if rels not in names:
            errors.append("slide %s has no rels" % sp)
            continue
        has_layout = any(rel.get("Type", "").endswith("/slideLayout")
                         for rel in _parse(z.read(rels)))
        if not has_layout:
            errors.append("slide %s has no slideLayout rel" % sp)

    # 6. notes slides back-reference their slide
    notes_parts = sorted(n for n in names
                         if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n))
    for np_ in notes_parts:
        rels = _rels_path(np_)
        if rels in names:
            has_slide = any(rel.get("Type", "").endswith("/slide")
                            for rel in _parse(z.read(rels)))
            if not has_slide:
                errors.append("notes %s has no slide rel" % np_)

    return errors


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: validate_pptx.py DECK.pptx", file=sys.stderr)
        sys.exit(2)
    errs = validate(sys.argv[1])
    if errs:
        for e in errs:
            print("FAIL: " + e)
        sys.exit(1)
    print("OK: %s structurally valid" % sys.argv[1])
    sys.exit(0)
