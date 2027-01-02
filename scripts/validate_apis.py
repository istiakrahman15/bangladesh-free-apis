#!/usr/bin/env python3
"""Validate apis.json against README.md.

Checks:
- apis.json parses, total matches the number of entries
- every entry has the required fields and names are unique
  (urls may repeat: two entries can share one docs page)
- auth / cors values come from the documented set, urls are http(s)
- no unknown fields, https / bangladesh_relevant are real booleans
- urls have a real hostname, no whitespace and no embedded credentials,
  and the hostname is not localhost or a private, loopback, link-local,
  multicast, reserved or unspecified IP address (a public docs link must
  not point at a local or internal address), and every hostname label is
  valid DNS (letters, digits and interior hyphens only, no underscores);
  names have no leading/trailing whitespace
- text fields are real strings with no pipe or control characters
  (a pipe would break the README markdown table), no leading/trailing
  whitespace, names have no square brackets and urls have no parentheses
  or backticks (either would break the README markdown link)
- the README link for each API points at the same url as apis.json
- https flag matches the url scheme, text fields are non-empty,
  names are unique ignoring case, categories match README headings
- every API name in apis.json appears in README.md and the README
  badge count matches total
- README API table rows have exactly 6 cells (a missing pipe merges
  the CORS and free-tier columns and breaks the rendered table), and
  every cell matches apis.json (description, auth, https, cors and
  free tier), so the README cannot silently drift from the data
- urls have no dot-dot path segment or percent-encoded slash or
  backslash (either can point a docs link somewhere other than where
  it reads), and text fields contain no markdown link syntax, which
  would inject a second link into the README table cell

Usage: python3 scripts/validate_apis.py [repo-root]
"""
import ipaddress
import json
import os
import re
import sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ("name", "description", "auth", "https", "cors",
            "category", "bangladesh_relevant", "free_tier", "url")
AUTH_VALUES = {"No", "apiKey", "OAuth"}
CORS_VALUES = {"Yes", "No", "Unknown"}


def main(root=ROOT):
    errors = []
    try:
        data = json.load(open(os.path.join(root, "apis.json"), encoding="utf-8"))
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
        for field in api:
            if field not in REQUIRED:
                errors.append(f"{name}: unknown field {field}")
        for field in ("https", "bangladesh_relevant"):
            if field in api and not isinstance(api[field], bool):
                errors.append(f"{name}: {field} must be true/false, got {api[field]!r}")
        url = api.get("url", "")
        if name.lower() in names:
            errors.append(f"{name}: duplicate name")
        names.add(name.lower())
        for field in ("name", "description", "free_tier", "category", "url"):
            value = api.get(field)
            if not isinstance(value, str):
                errors.append(f"{name}: {field} must be a string, got {value!r}")
            elif "|" in value or any(ord(ch) < 32 for ch in value):
                errors.append(f"{name}: {field} contains a pipe or control character")
        for field in ("description", "free_tier", "category"):
            if not str(api.get(field, "")).strip():
                errors.append(f"{name}: {field} is empty")
        if api.get("https") is not url.startswith("https://"):
            errors.append(f"{name}: https flag {api.get('https')!r} does not match url {url}")
        if not url.startswith(("https://", "http://")):
            errors.append(f"{name}: url is not http(s): {url}")
        if any(ch.isspace() for ch in url):
            errors.append(f"{name}: url contains whitespace: {url!r}")
        parsed = urlparse(url)
        host = parsed.hostname or ""
        if "." not in host:
            errors.append(f"{name}: url has no valid hostname: {url}")
        if parsed.username or parsed.password:
            errors.append(f"{name}: url contains embedded credentials")
        raw_host = parsed.netloc.rsplit("@", 1)[-1].split(":")[0]
        if raw_host != raw_host.lower():
            errors.append(f"{name}: url hostname is not lowercase: {raw_host}")
        if host.endswith("."):
            errors.append(f"{name}: url hostname ends with a dot: {host}")
        for label in host.split("."):
            if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?", label):
                errors.append(f"{name}: url hostname has an invalid DNS label {label!r}: {host}")
        if host == "localhost" or host.endswith(".localhost"):
            errors.append(f"{name}: url hostname is localhost: {host}")
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            ip = None
        if ip is not None and (ip.is_private or ip.is_loopback
                               or ip.is_link_local or ip.is_multicast
                               or ip.is_reserved or ip.is_unspecified):
            errors.append(f"{name}: url hostname is a non-public IP address: {host}")
        if parsed.port in (80, 443):
            errors.append(f"{name}: url uses a default port: {url}")
        if name != name.strip():
            errors.append(f"{name!r}: name has leading/trailing whitespace")
        for field in ("description", "free_tier", "category"):
            value = api.get(field)
            if isinstance(value, str) and value != value.strip():
                errors.append(f"{name}: {field} has leading/trailing whitespace")
        if isinstance(name, str) and ("[" in name or "]" in name):
            errors.append(f"{name}: name contains square brackets")
        if any(ch in url for ch in "()`"):
            errors.append(f"{name}: url contains parentheses or backtick: {url}")
        if parsed.query:
            errors.append(f"{name}: url contains a query string: {url}")
        if "//" in parsed.path:
            errors.append(f"{name}: url path contains a double slash: {url}")
        if ".." in parsed.path.split("/"):
            errors.append(f"{name}: url path contains a dot-dot segment: {url}")
        if any(enc in url.lower() for enc in ("%2f", "%5c")):
            errors.append(f"{name}: url contains an encoded slash: {url}")
        for field in ("description", "free_tier"):
            value = api.get(field)
            if isinstance(value, str) and "](" in value:
                errors.append(f"{name}: {field} contains markdown link syntax")
        if api.get("auth") not in AUTH_VALUES:
            errors.append(f"{name}: auth {api.get('auth')!r} not in {sorted(AUTH_VALUES)}")
        if api.get("cors") not in CORS_VALUES:
            errors.append(f"{name}: cors {api.get('cors')!r} not in {sorted(CORS_VALUES)}")
    readme = open(os.path.join(root, "README.md"), encoding="utf-8").read()
    headings = set(re.findall(r"^## \d+\. (.+)$", readme, re.M))
    for api in apis:
        if api.get("category") not in headings:
            errors.append(f"{api.get('name')}: category {api.get('category')!r} has no README heading")
    links = dict(re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", readme))
    for api in apis:
        if f"[{api['name']}](" not in readme:
            errors.append(f"{api['name']}: in apis.json but not linked in README.md")
        elif links.get(api["name"]) != api.get("url"):
            errors.append(
                f"{api['name']}: README link {links.get(api['name'])} "
                f"!= apis.json url {api.get('url')}")
    by_name = {api.get("name"): api for api in apis}
    for line in readme.splitlines():
        if line.startswith("| [") and "](" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 6:
                errors.append(
                    f"README.md: table row has {len(cells)} cells, "
                    f"expected 6: {line[:80]}")
                continue
            match = re.match(r"\[([^\]]+)\]\(", cells[0])
            api = by_name.get(match.group(1)) if match else None
            if api is None:
                continue
            expected = [api.get("description"), api.get("auth"),
                        "Yes" if api.get("https") else "No",
                        api.get("cors"), api.get("free_tier")]
            if cells[1:] != expected:
                errors.append(
                    f"{api.get('name')}: README row cells {cells[1:]} "
                    f"do not match apis.json {expected}")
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
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ROOT))
