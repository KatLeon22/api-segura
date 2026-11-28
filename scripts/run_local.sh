#!/usr/bin/env bash
# Reproduce localmente los controles del pipeline y deja todas las salidas en reports/.
# Requisitos: Python 3.12, Docker, opa (https://www.openpolicyagent.org/docs/latest/#running-opa).
# Uso: bash scripts/run_local.sh [paso]   pasos: pruebas sast sca politicas iac imagen dast todo
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
PASO="${1:-todo}"
TRIVY_IMAGE="${TRIVY_IMAGE:-aquasec/trivy:0.58.1}"
ZAP_IMAGE="${ZAP_IMAGE:-ghcr.io/zaproxy/zaproxy:stable}"

pruebas() {
  echo "== 3.3b/3.4 Pruebas automatizadas + cobertura"
  pytest tests -v --cov=app --cov-report=term-missing --cov-report=xml:reports/coverage.xml \
    --junitxml=reports/junit.xml | tee reports/pytest.txt
  echo "== 3.3c Traza de una solicitud (salida en reports/traza.txt)"
  pytest tests/test_tracing.py -s -q | tee reports/traza.txt
  echo "== 3.4 Evidencia ANTES (versión vulnerable aislada)"
  pytest tests_vulnerable -v -s | tee reports/antes-exploits.txt
}

sast() {
  echo "== 3.2b Pruebas de las reglas propias"
  semgrep --test semgrep/rules | tee reports/semgrep-test-reglas.txt
  echo "== 3.2b Reglas propias sobre la versión vulnerable (deben detectar BOLA y SQLi)"
  semgrep scan --config semgrep/rules vulnerable_app --metrics=off | tee reports/semgrep-vulnerable.txt
  echo "== 3.2a Análisis completo de la versión corregida"
  semgrep scan --config p/python --config semgrep/rules \
    --exclude vulnerable_app --exclude tests_vulnerable --exclude semgrep \
    --json --output reports/semgrep.json --metrics=off
  semgrep scan --config p/python --config semgrep/rules \
    --exclude vulnerable_app --exclude tests_vulnerable --exclude semgrep --metrics=off \
    | tee reports/semgrep.txt
}

sca() {
  echo "== 3.2c pip-audit"
  pip-audit -r requirements.txt --desc | tee reports/pip-audit.txt
  pip-audit -r requirements.txt --desc --format json -o reports/pip-audit.json
  echo "== 3.2d SBOM CycloneDX"
  rm -rf .venv-sbom && python -m venv .venv-sbom && .venv-sbom/bin/pip install -q -r requirements.txt
  cyclonedx-py environment .venv-sbom/bin/python --of JSON -o reports/sbom.cdx.json
  python scripts/deps_inventory.py requirements.in reports/sbom.cdx.json --buscar starlette \
    | tee reports/inventario-dependencias.txt
}

politicas() {
  echo "== 3.6c OPA"
  python scripts/dockerfile_to_json.py Dockerfile > policy_inputs/dockerfile.json
  python scripts/dockerfile_to_json.py policy_inputs/Dockerfile.inseguro > policy_inputs/dockerfile_inseguro.json
  python scripts/requirements_to_json.py requirements.txt > policy_inputs/requirements.json
  opa test policy -v | tee reports/opa-test.txt
  for f in dockerfile dockerfile_inseguro; do
    echo "--- $f"; opa eval -f pretty -d policy -i policy_inputs/$f.json "data.docker.deny"
    opa eval --fail-defined -d policy -i policy_inputs/$f.json "data.docker.deny[x]" >/dev/null
    echo "código de salida (0=permitido, 1=denegado): $?"
  done | tee reports/opa-eval.txt
  opa eval -f pretty -d policy -i policy_inputs/requirements.json "data.deps.deny" | tee -a reports/opa-eval.txt
}

iac() {
  echo "== 3.6b Checkov antes/después"
  checkov -d infra/insecure --framework terraform --compact | tee reports/checkov-insecure.txt
  checkov -d infra/secure --framework terraform --compact | tee reports/checkov-secure.txt
}

imagen() {
  echo "== 3.6a Docker + Trivy"
  docker build -t api-segura:local . | tee reports/docker-build.txt
  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock "$TRIVY_IMAGE" image api-segura:local \
    | tee reports/trivy.txt
  docker run --rm --entrypoint id api-segura:local | tee reports/docker-usuario.txt
}

dast() {
  echo "== 3.3a ZAP Baseline (solo contra 127.0.0.1)"
  docker rm -f api-lab >/dev/null 2>&1
  docker run -d --name api-lab -p 127.0.0.1:8000:8000 --read-only --tmpfs /tmp --cap-drop ALL \
    --security-opt no-new-privileges -e APP_JWT_SECRET="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')" \
    api-segura:local
  for i in $(seq 1 30); do curl -sf http://127.0.0.1:8000/health >/dev/null && break; sleep 1; done
  chmod 777 .zap
  docker run --rm --network host -v "$PWD/.zap:/zap/wrk:rw" "$ZAP_IMAGE" \
    zap-baseline.py -t http://127.0.0.1:8000 -c rules.tsv -I -J zap-report.json -r zap-report.html -w zap-report.md
  cp .zap/zap-report.* reports/
  docker logs api-lab > reports/api-container.log 2>&1
  docker rm -f api-lab >/dev/null
}

case "$PASO" in
  todo) pruebas; sast; sca; politicas; iac; imagen; dast ;;
  *) "$PASO" ;;
esac
