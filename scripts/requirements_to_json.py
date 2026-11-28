#!/usr/bin/env python3
"""Convierte requirements.txt en JSON para policy/deps.rego.
Uso: python scripts/requirements_to_json.py requirements.txt > policy/inputs/requirements.json
"""
import json
import re
import sys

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
    with open(path, encoding="utf-8") as fh:
        print(json.dumps(parse(fh.read()), indent=2))
