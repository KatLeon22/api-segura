#!/usr/bin/env bash
# Control derivado del incidente tj-actions/changed-files (CVE-2025-30066):
# resuelve cada acción "owner/repo@tag" del workflow al SHA del commit y lo reemplaza,
# dejando la etiqueta como comentario. Requiere gh autenticado.
# Uso: bash scripts/pin_actions.sh .github/workflows/security-pipeline.yml
set -euo pipefail
WF="${1:-.github/workflows/security-pipeline.yml}"
grep -oE 'uses: [A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@v[0-9][^ ]*' "$WF" | sort -u | while read -r _ ref; do
  repo="${ref%@*}"; tag="${ref#*@}"
  obj=$(gh api "repos/$repo/git/ref/tags/$tag" --jq '.object.sha + " " + .object.type')
  sha="${obj% *}"; type="${obj#* }"
  if [ "$type" = "tag" ]; then   # etiqueta anotada -> resolver al commit
    sha=$(gh api "repos/$repo/git/tags/$sha" --jq '.object.sha')
  fi
  echo "$repo@$tag -> $sha"
  sed -i "s#uses: $repo@$tag\$#uses: $repo@$sha  \# $tag#; s#uses: $repo@$tag #uses: $repo@$sha  \# $tag #" "$WF"
done
