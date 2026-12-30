#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate eventType/signType values in repository RTE/RTS JSON samples."""
import json
import sys
from pathlib import Path

from event_codes import EVENT_TYPES, SIGN_TYPES

ROOT = Path(__file__).resolve().parent

def main():
    errors = 0
    checked = 0
    for path in sorted(ROOT.rglob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        value = data.get("value", data)
        for item in value.get("rtes") or []:
            checked += 1
            code = item.get("eventType")
            if code not in EVENT_TYPES:
                errors += 1
                print(f"[UNKNOWN eventType] {path.relative_to(ROOT)}: {code!r}; "
                      f"description={item.get('description')!r}")
            else:
                print(f"[OK eventType] {path.relative_to(ROOT)}: "
                      f"{code} - {EVENT_TYPES[code]}")
        for item in value.get("rtss") or []:
            checked += 1
            code = item.get("signType")
            if code == 0 or code in SIGN_TYPES:
                label = "未知/仅文本描述" if code == 0 else SIGN_TYPES[code]
                print(f"[OK signType] {path.relative_to(ROOT)}: {code} - {label}")
            else:
                errors += 1
                print(f"[UNKNOWN signType] {path.relative_to(ROOT)}: {code!r}; "
                      f"description={item.get('description')!r}")
    print(f"\nChecked {checked} RSI entries; unknown codes: {errors}.")
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
