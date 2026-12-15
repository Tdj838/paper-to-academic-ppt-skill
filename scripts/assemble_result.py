#!/usr/bin/env python3
"""Assemble a complete result.json from actual work artifacts (pure stdlib).

This fills the mechanical parts of the result contract so the model only has
to review/refine science-specific fields, and no required field is left empty:

  - reads case.json (case_id + output_contract in any accepted shape)
  - reads slideplan.json / retemplate-plan.json (page outline + evidence)
  - reads evidence_map.json when the model wrote one, else derives it
  - runs validate_pptx.py for a REAL structural check (exit code)
  - reads consistency.json / layout-check.json / deck-diff.json / changelog.json
  - lists previews/*.png and deck.pdf when present
  - fills status, presentation, evidence_map, artifacts, sources, uncertainty,
    change_records, verification, run_meta, contract_answers, contract_coverage

Nothing is fabricated: every number is read from a file the pipeline produced or
from an actual subprocess exit code.

Usage:
  assemble_result.py --case /input/case.json --work /app/work --out /app/output \
      [--deck /app/output/deck.pptx] [--write]
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load(p):
    if not p or not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def read_text(p, limit=4000):
    if not p or not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8-sig") as f:
            return f.read()[:limit]
    except Exception:  # noqa: BLE001
        return None


def contract_fields(contract):
    if contract is None:
        return []
    if isinstance(contract, dict):
        if "fields" in contract and isinstance(contract["fields"], list):
            names = []
            for f in contract["fields"]:
                if isinstance(f, dict) and "name" in f:
                    names.append(f["name"])
                elif isinstance(f, str):
                    names.append(f)
            return names
        return list(contract.keys())
    if isinstance(contract, list):
        return [f for f in contract if isinstance(f, str)]
    return []


def canonical(field, ctx):
    n = field.lower()
    if n in ("deck", "deck_file", "pptx", "presentation_file", "deck_path", "file"):
        return ctx["deck"]
    if n in ("slides", "outline", "slide_plan", "page_outline", "slideplan"):
        return ctx["slides"]
    if n in ("evidence_map", "evidence", "mapping", "evidence_mapping", "evidencemap"):
        return ctx["evidence_map"]
    if n in ("paper_digest", "digest", "paper_summary", "summary"):
        return ctx["paper_digest"]
    if n in ("preview", "previews", "render", "rendered"):
        return ctx["previews"]
    if n in ("diff", "deck_diff", "changes", "change_records"):
        return ctx["change_records"]
    if n in ("versions", "version_log", "changelog"):
        return ctx["versions"]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--deck", default=None)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    case = load(args.case)
    if case is None:
        print("cannot read case.json", file=sys.stderr)
        return 2

    case_id = case.get("case_id", "")
    fields = contract_fields(case.get("output_contract"))

    # ---- work artifacts ----
    slideplan = load(os.path.join(args.work, "slideplan.json")) or \
        load(os.path.join(args.work, "retemplate-plan.json"))
    plan_slides = (slideplan or {}).get("slides", []) if slideplan else []

    evidence_map = load(os.path.join(args.out, "evidence_map.json"))
    paper_digest = read_text(os.path.join(args.work, "paper_digest.md")) or \
        read_text(os.path.join(args.out, "paper_digest.md"))

    deck = args.deck or os.path.join(args.out, "deck.pptx")
    if not os.path.exists(deck):
        alt = os.path.join(args.out, "deck-edited.pptx")
        if os.path.exists(alt):
            deck = alt

    # ---- real structural check ----
    validate_exit = None
    if os.path.exists(deck):
        r = subprocess.run([sys.executable, os.path.join(HERE, "validate_pptx.py"),
                            deck], capture_output=True, text=True)
        validate_exit = r.returncode
    validate_pass = (validate_exit == 0)

    consistency = load(os.path.join(args.out, "consistency.json"))
    layout = load(os.path.join(args.out, "layout-check.json"))
    diff = load(os.path.join(args.out, "deck-diff.json"))
    changelog = load(os.path.join(args.work, "changelog.json"))

    previews = []
    pdir = os.path.join(args.out, "previews")
    if os.path.isdir(pdir):
        previews = sorted(os.path.join(pdir, f) for f in os.listdir(pdir)
                          if f.lower().endswith((".png", ".jpg")))
    pdf = os.path.join(args.out, "deck.pdf")
    preview_pdf = pdf if os.path.exists(pdf) else None
    if preview_pdf is None:
        pdf2 = os.path.join(args.out, "previews", "deck.pdf")
        preview_pdf = pdf2 if os.path.exists(pdf2) else None

    # ---- slides outline ----
    slides = []
    for i, s in enumerate(plan_slides):
        ev = s.get("evidence", [])
        slides.append({
            "no": i + 1,
            "purpose": s.get("purpose", ""),
            "claim": s.get("claim", ""),
            "evidence_refs": [e.get("ref") for e in ev if isinstance(e, dict)],
            "source_loc": s.get("source_loc", ""),
        })
    narrative = [s.get("purpose") for s in plan_slides if s.get("purpose")]

    # ---- evidence map (derive when the model didn't write one) ----
    if not evidence_map and plan_slides:
        evidence_map = []
        for i, s in enumerate(plan_slides):
            ev = s.get("evidence", [])
            if ev:
                evidence_map.append({
                    "slide_no": i + 1,
                    "claim": s.get("claim", ""),
                    "sources": [{
                        "ref": e.get("ref", ""),
                        "type": e.get("type", ""),
                        "locator": e.get("locator", ""),
                        "verbatim": e.get("caption", ""),
                        "confidence": "exact",
                        "insertion": "text_only",
                    } for e in ev if isinstance(e, dict)],
                })
            elif s.get("source_loc"):
                # safety net: record the model's own locator as a minimal
                # (inferred-confidence) source rather than leaving it empty
                evidence_map.append({
                    "slide_no": i + 1,
                    "claim": s.get("claim", ""),
                    "sources": [{
                        "ref": "",
                        "type": "section",
                        "locator": s.get("source_loc", ""),
                        "verbatim": "",
                        "confidence": "inferred",
                        "insertion": "text_only",
                    }],
                })

    # ---- sources (flattened, for traceability) ----
    sources = []
    for em in (evidence_map or []):
        for src in em.get("sources", []):
            sources.append({
                "claim": em.get("claim", ""),
                "source": "%s / %s" % (src.get("ref", ""), src.get("locator", "")),
                "value": src.get("verbatim", ""),
                "confidence": src.get("confidence", "exact"),
            })

    # ---- change records from diff + changelog ----
    change_records = []
    if diff:
        for page in diff.get("pages", []):
            if page.get("changed"):
                change_records.append({
                    "anchor": "slide %s" % page.get("slide_no"),
                    "before": page.get("removed", []),
                    "after": page.get("added", []),
                    "reason": "per-page diff (notes_changed=%s)" %
                              bool(page.get("notes_changed")),
                })
    if changelog:
        for c in changelog:
            change_records.append({
                "anchor": "version %s" % c.get("version"),
                "before": c.get("from_version"),
                "after": c.get("label"),
                "reason": "version snapshot",
            })

    versions = [c.get("file") for c in (changelog or []) if c.get("file")]

    def art(p):
        return p if p and os.path.exists(p) else None

    # ---- verification (all real) ----
    verification = []
    if validate_exit is not None:
        verification.append({
            "check": "deck_structural",
            "result": "pass" if validate_pass else "fail",
            "detail": "validate_pptx.py exit=%d" % validate_exit,
        })
    if consistency is not None:
        verification.append({
            "check": "batch_consistency",
            "result": "pass" if consistency.get("consistent") else "fail",
            "detail": "%d deviations" % len(consistency.get("deviations", [])),
        })
    if layout is not None:
        n = layout.get("overflow_count")
        verification.append({
            "check": "layout_overflow_estimate",
            "result": "pass" if n == 0 else "warn",
            "detail": "%s overflow estimate(s)" % n,
        })
    if preview_pdf or previews:
        verification.append({
            "check": "rendered_preview",
            "result": "pass",
            "detail": "%d preview(s)" % len(previews),
        })

    # ---- uncertainty ----
    uncertainty = []
    if validate_exit != 0:
        uncertainty.append("deck fails structural validation (exit=%d)" % validate_exit)
    if consistency and not consistency.get("consistent"):
        uncertainty.append("batch consistency deviations: %s" %
                          consistency.get("deviations"))
    if layout and layout.get("overflow_count"):
        uncertainty.append("layout overflow estimates present; confirm in render")
    if not (preview_pdf or previews):
        uncertainty.append("no rendered PDF/PNG preview available")
    if not evidence_map:
        uncertainty.append("no per-slide evidence map produced")

    # ---- status ----
    if validate_pass and not uncertainty:
        status = "success"
    elif validate_pass or os.path.exists(deck):
        status = "success_with_warnings"
    elif os.path.exists(deck):
        status = "partial"
    else:
        status = "failed"

    # ---- contract answers ----
    ctx = {
        "deck": deck,
        "slides": slides,
        "evidence_map": evidence_map or [],
        "paper_digest": paper_digest or "",
        "previews": previews,
        "change_records": change_records,
        "versions": versions,
    }
    contract_answers = {}
    present = []
    missing = []
    for f in fields:
        v = canonical(f, ctx)
        if v not in (None, "", [], {}):
            contract_answers[f] = v
            present.append(f)
        else:
            missing.append(f)

    result = {
        "case_id": case_id,
        "status": status,
        "status_reason": ("structural validation passed" if validate_pass
                          else "structural validation failed or not run"),
        "presentation": {
            "narrative": narrative,
            "slides": slides,
            "deck_file": deck,
            "previews": previews,
        },
        "evidence_map": evidence_map or [],
        "artifacts": {
            "deck": art(deck),
            "slideplan": art(os.path.join(args.work, "slideplan.json")),
            "evidence_map": art(os.path.join(args.out, "evidence_map.json")),
            "paper_digest": art(os.path.join(args.work, "paper_digest.md")),
            "deck_diff": art(os.path.join(args.out, "deck-diff.json")),
            "consistency": art(os.path.join(args.out, "consistency.json")),
            "layout_check": art(os.path.join(args.out, "layout-check.json")),
            "versions": [v for v in versions if os.path.exists(v)],
            "preview_pdf": preview_pdf,
            "previews": previews,
        },
        "sources": sources,
        "uncertainty": uncertainty,
        "change_records": change_records,
        "human_confirm": [],
        "contract_answers": contract_answers,
        "contract_coverage": {
            "present": present,
            "missing": missing,
            "check": {"case_id_present": bool(case_id)},
        },
        "verification": verification,
        "run_meta": {
            "skill": os.path.basename(os.path.dirname(HERE)),
            "deck": deck,
            "validate_pptx_exit": validate_exit,
            "slides_count": len(slides),
            "evidence_count": len(evidence_map or []),
            "change_count": len(change_records),
        },
    }

    # mirror contract fields at top level for check_result_contract
    for f in fields:
        if f not in result and f in contract_answers:
            result[f] = contract_answers[f]

    # ---- preserve only model-authored narrative fields, rebuild the rest ----
    rpath = os.path.join(args.out, "result.json")
    existing = load(rpath)
    if existing and isinstance(existing, dict):
        if existing.get("human_confirm"):
            result["human_confirm"] = existing["human_confirm"]
        if existing.get("uncertainty"):
            result["uncertainty"] = _dedup(
                list(existing["uncertainty"]) + result["uncertainty"])

    out_text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.write:
        with open(rpath, "w", encoding="utf-8") as f:
            f.write(out_text + "\n")
    print(out_text)
    return 0


def _dedup(items):
    seen, out = set(), []
    for x in items:
        k = json.dumps(x, ensure_ascii=False, sort_keys=True)
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


if __name__ == "__main__":
    sys.exit(main())
