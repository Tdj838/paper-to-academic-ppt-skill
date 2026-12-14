#!/usr/bin/env python3
"""Verify /app/output/result.json against the case's output_contract.

Parses output_contract as dict, list, or {"fields": [...]}.  Checks that
case_id is present and every contract field has a non-empty value; with
--check-files, verifies that referenced local file paths exist.

Exit: 0 pass, 1 contract mismatch, 2 cannot determine contract.
"""
import argparse
import json
import os
import sys


def load(p):
    if not p or not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def contract_fields(contract):
    """Return a list of field names from any accepted contract shape."""
    if contract is None:
        return None
    if isinstance(contract, dict):
        if "fields" in contract and isinstance(contract["fields"], list):
            names = []
            for f in contract["fields"]:
                if isinstance(f, dict) and "name" in f:
                    names.append(f["name"])
                elif isinstance(f, str):
                    names.append(f)
            return names or None
        return list(contract.keys()) or None
    if isinstance(contract, list):
        return [f for f in contract if isinstance(f, str)] or None
    return None


def get_value(result, field):
    """Look up a contract field in result top level or contract_answers."""
    if isinstance(result, dict):
        if field in result and result[field] not in (None, "", [], {}):
            return result[field]
        answers = result.get("contract_answers")
        if isinstance(answers, dict) and answers.get(field) not in (None, "", [], {}):
            return answers[field]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--check-files", action="store_true")
    args = ap.parse_args()

    case = load(args.case)
    result = load(args.result)
    if case is None or result is None:
        print("cannot read case.json or result.json", file=sys.stderr)
        return 2

    contract = case.get("output_contract")
    fields = contract_fields(contract)
    if fields is None:
        print("cannot determine output_contract fields", file=sys.stderr)
        return 2

    missing = []
    for field in fields:
        v = get_value(result, field)
        if v is None:
            missing.append(field)

    if not result.get("case_id"):
        missing.append("case_id")

    file_missing = []
    if args.check_files:
        def walk(o):
            if isinstance(o, str) and o.startswith("/") and not o.endswith((".json", ".md", ".txt", ".csv", ".pptx", ".pdf", ".png")):
                return
            if isinstance(o, str) and o.startswith("/"):
                if not os.path.exists(o):
                    file_missing.append(o)
            elif isinstance(o, dict):
                for x in o.values():
                    walk(x)
            elif isinstance(o, list):
                for x in o:
                    walk(x)
        walk(result)

    ok = not missing and not file_missing
    print(json.dumps({
        "ok": ok,
        "contract_fields": fields,
        "missing_fields": missing,
        "missing_files": file_missing,
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
