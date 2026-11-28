#!/usr/bin/env python3
"""Convierte requirements.txt en JSON para policy/deps.rego.
Uso: python scripts/requirements_to_json.py requirements.txt > policy_inputs/requirements.json
"""
import json
import re
import sys


def read_text_any(path: str) -> str:
    """Lee UTF-8, UTF-8 con BOM o UTF-16 (PowerShell 5 guarda `pip freeze >` en UTF-16)."""
    raw = open(path, "rb").read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")

LINE = re.compile(r"^(?P<name>[A-Za-z0-9_.\-\[\]]+)\s*(?P<op>==|>=|<=|~=|!=|>|<)?\s*(?P<version>[^;\s#]*)")


def parse(text: str) -> dict:
    deps = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = LINE.match(line)
        if m:
            deps.append({"name": m["name"].lower(), "op": m["op"] or "", "version": m["version"], "line": line})
    return {"dependencies": deps}


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "requirements.txt"
    print(json.dumps(parse(read_text_any(path)), indent=2))
