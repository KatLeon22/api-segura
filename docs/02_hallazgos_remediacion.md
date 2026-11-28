# 3.4 Hallazgos confirmados, remediación y retest

> Las secciones "Respuesta observada" y "Resultado del retest" deben completarse con la salida
> REAL de tus ejecuciones (`reports/antes-exploits.txt`, `reports/pytest.txt`). No copiar valores
> esperados como si fueran observados.

## DEF-01 · BOLA/IDOR en `GET /documents/{doc_id}` (CWE-639, OWASP API1:2023, ASVS 8.2.2)

| Campo | Detalle |
|---|---|
| Recurso afectado | `GET /documents/{doc_id}` — `vulnerable_app/repository_vuln.py::get_document_by_id` |
| Condiciones de reproducción | Usuario autenticado `bob` (rol user). Enumerar `doc_id` 1..9 con su propio token. Ejecutar: `pytest tests_vulnerable -k def01 -s` o con curl contra `uvicorn vulnerable_app.main:app --host 127.0.0.1 --port 8001` |
| Respuesta observada | _(pegar)_ 200 con el documento id=2 "Salarios 2026 (ficticio)", `owner_id=1`, clasificación confidencial |
| Causa raíz | La consulta filtraba solo por `id`; la identidad del token se usaba para autenticar pero nunca para autorizar el acceso al objeto. Ids secuenciales facilitan la enumeración |
| Impacto | Cualquier usuario autenticado lee todos los documentos, incluidos confidenciales (confidencialidad alta) |
| Cambio aplicado | `app/repository.py::get_document_for_owner` agrega `AND owner_id = ?`; el endpoint devuelve 404 uniforme (no confirma existencia); traza `authz.decision`. Eliminación pasa por `authz.can_delete_document` |
| Prevención de reintroducción | Regla Semgrep `bola-consulta-documento-sin-propietario` (ERROR, bloqueante en CI) |
| Retest negativo | `test_02_denegacion_de_recurso_ajeno_BOLA`, `test_def01_negativa_enumeracion_...` → _(pegar PASSED)_ |
| Retest positivo | `test_01_acceso_legitimo...`, `test_def01_positiva_...` → _(pegar PASSED)_ |

## DEF-02 · Inyección SQL en `GET /documents/search` (CWE-89, OWASP A05:2025, ASVS 1.2.4)

| Campo | Detalle |
|---|---|
| Recurso afectado | `GET /documents/search?q=` — `vulnerable_app/repository_vuln.py::search_documents` |
| Condiciones de reproducción | `bob` autenticado; `q=%' OR 1=1 --` y `q=x' UNION SELECT id, id, username, password_hash, role FROM users --` |
| Respuesta observada | _(pegar)_ 200 con documentos de `owner_id` 1 y 2; con UNION aparecen usuarios y hashes `pbkdf2_sha256$...` |
| Causa raíz | Construcción del SQL con f-string mezclando datos del cliente con la estructura de la consulta; ausencia de validación de `q` |
| Impacto | Lectura completa de la BD (documentos ajenos y hashes); posibilidad de alterar datos según el motor |
| Cambio aplicado | `search_documents_for_owner` con marcadores `?` (el comodín `%` se agrega al valor, no al SQL); validación positiva de `q` (1-50 caracteres, patrón alfanumérico) → 422 |
| Prevención de reintroducción | Regla Semgrep `sql-construido-con-cadenas` (ERROR, bloqueante) |
| Retest negativo | `test_def02_negativa_cargas...` (HTTP) y `test_def02_negativa_defensa_en_profundidad...` (capa de datos sin validación) |
| Retest positivo | `test_def02_positiva_busqueda_legitima` |

## Comparación antes/después reproducible

```bash
pytest tests_vulnerable -v -s        # ANTES: las 3 pruebas PASAN porque el abuso es posible
pytest tests -v -k "def01 or def02 or test_02 or test_04"   # DESPUÉS: PASAN porque el abuso ya no es posible
diff -u vulnerable_app/repository_vuln.py app/repository.py > reports/diff-remediacion.txt
git log -p -- app/repository.py       # si la corrección se registró como commit (recomendado)
```
