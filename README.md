# API de Recursos Internos — Auditoría, remediación y automatización de controles

Curso Seguridad en Aplicaciones · Maestría en Seguridad Informática · UMG
Autora: Kateryn Johana De León Hernández

API REST (FastAPI) con autenticación JWT, dos usuarios de prueba con rol `user` (alice, bob) y uno
`admin`, documentos asociados a su propietario, una operación protegida por rol
(`/admin/users`) y un endpoint que procesa entradas del cliente (`/documents/search`).

> ⚠️ `vulnerable_app/` y `tests_vulnerable/` contienen la versión **deliberadamente vulnerable**
> (antes de la remediación). Ejecutar solo en `127.0.0.1`, nunca exponer a Internet. No se
> incluye en la imagen Docker ni en el análisis bloqueante.

## Estructura
| Ruta | Contenido | Apartado |
|---|---|---|
| `app/` | Versión corregida (se libera) | 3.3, 3.4 |
| `vulnerable_app/` | Versión vulnerable aislada (DEF-01 BOLA, DEF-02 SQLi) | 3.4 |
| `tests/` | Pruebas de control de acceso, regresión, trazas y unitarias | 3.3b, 3.3c, 3.4 |
| `tests_vulnerable/` | Pruebas que demuestran el abuso ANTES de corregir | 3.4 |
| `semgrep/rules/` | 3 reglas propias + casos de prueba (`ruleid:` / `ok:`) | 3.2b |
| `requirements.in` / `requirements.txt` | Dependencias directas / fijadas (directas + transitivas) | 3.2c |
| `scripts/deps_inventory.py` | Clasifica el SBOM en directas/transitivas y localiza un paquete | 3.2d |
| `.github/workflows/security-pipeline.yml` | Pipeline con criterios de bloqueo B1-B3 | 3.5 |
| `Dockerfile`, `.dockerignore` | Imagen multi-etapa, usuario sin privilegios | 3.6a |
| `infra/insecure`, `infra/secure` | Terraform antes/después para Checkov | 3.6b |
| `policy/` | Políticas Rego + pruebas unitarias | 3.6c |
| `policy_inputs/` | Entradas permitida/denegada para OPA (fuera de `policy/` para que OPA no las cargue como datos) | 3.6c |
| `.zap/rules.tsv` | Umbral ZAP (FAIL bloquea, WARN advierte) | 3.3a, 3.5 |
| `docs/` | Arquitectura, amenazas, requisitos, hallazgos, incidente, demo CI, indicadores | 3.1–3.7 |
| `reports/`, `evidencias/` | Salidas generadas y capturas | todas |

## Instalación (Windows, PowerShell en VS Code)
```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv   # o: py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1          # si falla: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt -r requirements-dev.txt
# Herramientas de análisis, cada una aislada para evitar conflictos de versiones:
pip install pipx; pipx ensurepath     # cerrar y reabrir la terminal después
pipx install semgrep; pipx install pip-audit; pipx install cyclonedx-bom; pipx install checkov
```
`requirements.txt` ya contiene las versiones fijadas (salida de `pip freeze`). Para regenerarlo:
`pip install -r requirements.in` y `pip freeze | Out-File -Encoding utf8 requirements.txt`
(en PowerShell 5, `>` guarda en UTF-16; los scripts lo toleran, pero UTF-8 es preferible).

Herramientas externas: Docker Desktop y [OPA](https://www.openpolicyagent.org/docs/latest/#running-opa)
(`opa.exe` en el PATH). Trivy y ZAP se ejecutan como contenedores. `scripts/run_local.sh` se ejecuta
desde **Git Bash** (activar el entorno con `source .venv/Scripts/activate`).

## Ejecución de la API
```bash
export APP_JWT_SECRET="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')"
uvicorn app.main:app --host 127.0.0.1 --port 8000
# PowerShell: $env:APP_JWT_SECRET = "clave-de-laboratorio-0123456789abcdef"
# login
curl -s -X POST localhost:8000/auth/login -H 'Content-Type: application/json' \
     -d '{"username":"alice","password":"Alice-Lab-2026!"}'
```
Credenciales ficticias de laboratorio (modificables con `LAB_ALICE_PASSWORD`, etc.):
alice / `Alice-Lab-2026!`, bob / `Bob-Lab-2026!`, admin / `Admin-Lab-2026!`.

## Reproducción de los controles
```bash
bash scripts/run_local.sh            # todo; o un paso: pruebas | sast | sca | politicas | iac | imagen | dast
```
Cada paso deja su salida en `reports/`. Equivalencias con el pipeline en
`.github/workflows/security-pipeline.yml`.

## Criterios de bloqueo
| Criterio | Bloquea | Solo advierte |
|---|---|---|
| B1 Pruebas de seguridad | cualquier prueba fallida | — |
| B2 Umbral de hallazgos | Semgrep ERROR · pip-audit sin excepción · Trivy HIGH/CRITICAL con parche · ZAP FAIL | Semgrep WARNING · Trivy MEDIUM/LOW o sin parche · ZAP WARN |
| B3 Política | OPA `deny` (Dockerfile/dependencias) · Checkov obligatorios | OPA `warn` · Checkov completo |
