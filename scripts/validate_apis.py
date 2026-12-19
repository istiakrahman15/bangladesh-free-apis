#!/usr/bin/env python3
"""Validate apis.json against README.md.

Checks:
- apis.json parses, total matches the number of entries
- every entry has the required fields and names are unique
  (urls may repeat: two entries can share one docs page)
- auth / cors values come from the documented set, urls are http(s)
- every API name in apis.json appears in README.md and the README
  badge count matches total

Usage: python3 scripts/validate_apis.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ("name", "description", "auth", "https", "cors",
            "category", "bangladesh_relevant", "free_tier", "url")
AUTH_VALUES = {"No", "apiKey", "OAuth"}
CORS_VALUES = {"Yes", "No", "Unknown"}


def main():
    errors = []
    try:
        data = json.load(open(os.path.join(ROOT, "apis.json"), encoding="utf-8"))
    except Exception as e:
        print(f"FAILED: apis.json unreadable: {e}")
        return 1
    apis = data.get("apis", [])
    if data.get("total") != len(apis):
        errors.append(f"total {data.get('total')} != {len(apis)} entries")
    names = set()
    for api in apis:
        name = api.get("name", "<unnamed>")
        for field in REQUIRED:
            if field not in api:
                errors.append(f"{name}: missing field {field}")
        if name in names:
            errors.append(f"{name}: duplicate name")
        names.add(name)
        url = api.get("url", "")
        if not url.startswith(("https://", "http://")):
            errors.append(f"{name}: url is not http(s): {url}")
        if api.get("auth") not in AUTH_VALUES:
            errors.append(f"{name}: auth {api.get('auth')!r} not in {sorted(AUTH_VALUES)}")
        if api.get("cors") not in CORS_VALUES:
            errors.append(f"{name}: cors {api.get('cors')!r} not in {sorted(CORS_VALUES)}")
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    for api in apis:
        if f"[{api['name']}](" not in readme:
            errors.append(f"{api['name']}: in apis.json but not linked in README.md")
    badge = re.search(r"badge/APIs-(\d+)-blue", readme)
    if not badge:
        errors.append("README.md: APIs badge not found")
    elif int(badge.group(1)) != len(apis):
        errors.append(f"README badge {badge.group(1)} != {len(apis)} APIs")
    if errors:
        print(f"FAILED ({len(errors)} problems):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK: {len(apis)} APIs, apis.json and README.md agree.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
