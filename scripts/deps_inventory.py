#!/usr/bin/env python3
"""Clasifica los componentes del SBOM en directos (requirements.in) y transitivos, y
permite localizar un paquete afectado por una alerta posterior.

Uso:
  python scripts/deps_inventory.py requirements.in reports/sbom.cdx.json
  python scripts/deps_inventory.py requirements.in reports/sbom.cdx.json --buscar starlette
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


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    req_in, sbom_path = sys.argv[1], sys.argv[2]
    buscar = norm(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--buscar" else None

    directos = {norm(re.split(r"[<>=~!\[; ]", l.strip())[0])
                for l in read_text_any(req_in).splitlines() if l.strip() and not l.lstrip().startswith("#")}
    sbom = json.loads(read_text_any(sbom_path))

    comps = sbom.get("components", [])
    by_ref = {c.get("bom-ref"): c for c in comps}
    # Grafo de dependencias de CycloneDX: quién depende de quién
    padres: dict[str, list[str]] = {}
    for d in sbom.get("dependencies", []):
        for hijo in d.get("dependsOn", []):
            padres.setdefault(hijo, []).append(d["ref"])

    print(f"Formato: {sbom.get('bomFormat')} {sbom.get('specVersion')} | componentes: {len(comps)}")
    print(f"{'TIPO':<11}{'COMPONENTE':<28}{'VERSIÓN':<14}PURL")
    for c in sorted(comps, key=lambda c: (norm(c['name']) not in directos, norm(c['name']))):
        tipo = "directo" if norm(c["name"]) in directos else "transitivo"
        print(f"{tipo:<11}{c['name']:<28}{c.get('version', ''):<14}{c.get('purl', '')}")

    if buscar:
        print(f"\nBúsqueda de '{buscar}':")
        hallado = [c for c in comps if norm(c["name"]) == buscar]
        if not hallado:
            print("  No está en el SBOM -> la alerta no afecta a esta liberación.")
        for c in hallado:
            cadena = [n["name"] for n in (by_ref.get(p) for p in padres.get(c.get("bom-ref"), [])) if n]
            print(f"  {c['name']} {c.get('version')} ({c.get('purl')}) - lo requieren: {cadena or ['(raíz)']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
