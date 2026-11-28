# Guía de trabajo y evidencias (orden recomendado)

La tarea se califica solo con evidencia de ejecuciones propias. Este repositorio trae el código,
las pruebas, las reglas y la configuración; **los reportes y capturas los generas tú**.

| Paso | Qué hacer | Evidencia (guardar en `evidencias/<apartado>/`) | Rúbrica |
|---|---|---|---|
| 0 | Crear repo en GitHub, `git init`, primer push (pipeline debe fallar por dependencias sin fijar — ver docs/04) | Captura de Actions ❌ + SHA | 3.5 |
| 1 | Instalar, `pip freeze > requirements.txt`, commit y push | Captura de Actions + SHA | 3.5 |
| 2 | Exportar diagrama de docs/01 | Imagen del diagrama | 3.1 (10) |
| 3 | `bash scripts/run_local.sh pruebas` | `reports/pytest.txt`, `traza.txt`, `antes-exploits.txt`, cobertura | 3.3b, 3.3c, 3.4 |
| 4 | `bash scripts/run_local.sh sast` | `semgrep-test-reglas.txt` (reglas probadas), `semgrep-vulnerable.txt` (detecta), `semgrep.json` (corregida) | 3.2a-b |
| 5 | `bash scripts/run_local.sh sca` | `pip-audit.txt/json`, `sbom.cdx.json`, `inventario-dependencias.txt` | 3.2c-d |
| 6 | `bash scripts/run_local.sh imagen` y `dast` | `trivy.txt`, `docker-usuario.txt` (uid=10001), `zap-report.html/json` | 3.6a, 3.3a |
| 7 | `bash scripts/run_local.sh iac` y `politicas` | `checkov-insecure.txt` vs `checkov-secure.txt`, `opa-test.txt`, `opa-eval.txt` | 3.6b-c |
| 8 | Demo de bloqueo BOLA (docs/04 pasos 3-4) | Capturas ❌/✅ con SHA y enlaces | 3.5 (15) |
| 9 | `bash scripts/pin_actions.sh` y commit | diff del workflow | 3.2e |
| 10 | Llenar docs/02 y docs/05 con resultados reales | — | 3.4, 3.7 |
| 11 | Redactar el informe PDF (15-20 págs.) | — | todo |

## Análisis ZAP: limitaciones que debes verificar y documentar
1. Baseline es **pasivo** (no envía ataques) y no está **autenticado**: no alcanza los endpoints protegidos con datos reales, por lo que no puede detectar BOLA ni la inyección.
2. El spider sigue enlaces HTML; una API JSON expone pocas rutas descubribles y los parámetros de ruta (`/documents/{id}`) no se infieren. Verifica en el reporte qué URLs alcanzó y compáralas con `/openapi.json`.
3. (Opcional para mejorar cobertura) `zap-api-scan.py -t http://127.0.0.1:8000/openapi.json -f openapi` con un token en la cabecera; documentarlo como ejecución separada.

## Cómo presentar cada captura en el informe
Herramienta y versión · propósito · resultado interpretado · vínculo con el archivo/control (ej.: "Semgrep 1.x, regla `bola-consulta-documento-sin-propietario`, detecta `vulnerable_app/repository_vuln.py:9`, respalda R1/DEF-01").
