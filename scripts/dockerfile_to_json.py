#!/usr/bin/env python3
"""Convierte un Dockerfile en JSON para evaluarlo con OPA (policy/docker.rego).
Uso: python scripts/dockerfile_to_json.py Dockerfile > policy/inputs/dockerfile.json
Formato: {"instructions": [{"cmd": "from", "value": "python:3.12-slim AS builder", "stage": 0}, ...]}
"""
import json
import sys


def parse(text: str) -> dict:
    instructions, stage, buf = [], -1, ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or (line.startswith("#") and not buf):
            continue
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        line, buf = buf + line, ""
        cmd, _, value = line.partition(" ")
        cmd = cmd.lower()
        if cmd == "from":
            stage += 1
        instructions.append({"cmd": cmd, "value": value.strip(), "stage": stage})
    return {"instructions": instructions, "stages": stage + 1}


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "Dockerfile"
    with open(path, encoding="utf-8") as fh:
        print(json.dumps(parse(fh.read()), indent=2, ensure_ascii=False))
