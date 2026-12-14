#!/usr/bin/env python3
"""Build an editable .pptx from a template and a slide-plan JSON.

Thin CLI wrapper over pptx_lib.build_deck.  The slide plan schema is
documented in references/slide-plan-schema.md.

Exit codes: 0 ok; 2 missing input; 1 build error.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pptx_lib  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--images-dir", default=None)
    args = ap.parse_args()

    if not os.path.exists(args.template):
        print("template not found: %s" % args.template, file=sys.stderr)
        return 2
    if not os.path.exists(args.plan):
        print("plan not found: %s" % args.plan, file=sys.stderr)
        return 2

    with open(args.plan, "r", encoding="utf-8-sig") as f:
        plan = json.load(f)

    try:
        res = pptx_lib.build_deck(args.template, plan, args.out,
                                  images_dir=args.images_dir)
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "failed", "detail": str(e)},
                         ensure_ascii=False))
        return 1

    res["status"] = "ok" if not res.get("warnings") else "warnings"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
