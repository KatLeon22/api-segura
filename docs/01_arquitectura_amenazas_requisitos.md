# 3.1 Caracterización de la aplicación y requisitos de seguridad

## a) Arquitectura, activos, límites de confianza y flujos

Pegar en https://mermaid.live (o redibujar en draw.io/Lucidchart) y exportar como imagen para el informe.

```mermaid
flowchart LR
  subgraph Z0["Zona no confiable"]
    C["Cliente HTTP<br/>(curl / pytest / ZAP)"]
  end
  subgraph Z1["Límite de confianza 1: contenedor api-segura (UID 10001, FS solo lectura)"]
    MW["Middleware<br/>X-Request-ID + cabeceras"]
    AUTH["Autenticación<br/>POST /auth/login · JWT HS256"]
    AZ["Autorización<br/>app/authz.py + filtro owner_id"]
    VAL["Validación Pydantic<br/>extra=forbid, patrones"]
    EP["Endpoints REST<br/>/documents · /admin/users"]
    REPO["Repositorio<br/>SQL parametrizado"]
  end
  subgraph Z2["Límite de confianza 2: persistencia"]
    DB[("SQLite /tmp/app.db<br/>users · documents")]
  end
  subgraph Z3["Componentes externos (cadena de suministro)"]
    PYPI["PyPI: fastapi, starlette,<br/>pydantic, PyJWT, uvicorn"]
    IMG["Imagen base python:3.12-slim"]
    GHA["GitHub Actions + acciones de terceros"]
  end
  SECRET["Secreto JWT<br/>(variable de entorno)"]

  C -- "1. credenciales (HTTPS en prod)" --> MW --> AUTH
  AUTH -- "2. token firmado" --> C
  C -- "3. Bearer token + id / q" --> MW --> VAL --> EP --> AZ --> REPO
  REPO -- "4. consulta WHERE owner_id=?" --> DB
  SECRET -. firma/valida .-> AUTH
  PYPI -. build .-> Z1
  IMG -. build .-> Z1
  GHA -. construye y prueba .-> Z1
```

**Activos:** A1 documentos (incluye clasificación *confidencial*), A2 credenciales y hashes de usuarios, A3 secreto de firma JWT, A4 tokens de acceso, A5 integridad del artefacto (código, dependencias, imagen), A6 disponibilidad de la API.

**Superficies de ataque:** `POST /auth/login`, `GET/DELETE /documents/{id}` (identificador controlado por el cliente), `GET /documents/search?q=` (entrada libre hacia SQL), `POST /documents` (cuerpo JSON), `GET /admin/users` (función privilegiada), dependencias y acciones de CI.

## b) Matriz de riesgos (mínimo 4 amenazas)

| ID | Amenaza (STRIDE) | Activo | Condición de riesgo | Impacto | Prob. | Riesgo | Control propuesto / implementado |
|---|---|---|---|---|---|---|---|
| T1 | BOLA/IDOR - acceso a objeto ajeno (Information disclosure / Elevation) | A1 | `GET /documents/{id}` consultaba solo por `id` | Alto: un usuario lee documentos confidenciales de otros | Alta (ids secuenciales) | **Alto** | Filtro `owner_id` en la consulta, 404 uniforme, regla Semgrep propia, pruebas de regresión |
| T2 | Inyección SQL en búsqueda (Tampering / Disclosure) | A1, A2 | `q` concatenado en el SQL | Crítico: lectura de toda la BD, incluidos hashes | Alta | **Crítico** | Consulta parametrizada + validación positiva de `q` + regla Semgrep |
| T3 | Falsificación o reutilización de token (Spoofing) | A3, A4 | Aceptar `alg=none`, tokens sin `exp` o con secreto débil/embebido | Alto: suplantación, incluso de admin | Media | **Alto** | Lista blanca HS256, `exp/iss/aud` obligatorios, TTL 30 min, secreto por entorno, rol leído de la BD |
| T4 | Escalamiento de función (Elevation of privilege) | A2 | Endpoint administrativo sin verificación de rol | Alto: enumeración de usuarios | Media | **Alto** | `authz.can_list_users` (denegar por defecto), prueba 05 |
| T5 | Dependencia o acción de CI comprometida (Tampering) | A5, A3 | Versiones no fijadas, acciones por etiqueta mutable | Crítico: ejecución de código en build, robo de secretos | Media | **Alto** | Versiones `==`, pip-audit, SBOM, política OPA de dependencias, acciones por SHA, `permissions: contents: read` |
| T6 | Fuerza bruta de credenciales (Spoofing) | A2 | Login sin límite de intentos | Medio | Media | **Medio** | PBKDF2 600k iteraciones, mensaje genérico. **Pendiente:** límite de intentos (riesgo residual) |

## c) Requisitos de seguridad verificables (OWASP ASVS 5.0.0)

| Req. | Requisito | ASVS 5.0.0 | Criterio de comprobación (objetivo) | Prueba |
|---|---|---|---|---|
| R1 | Toda lectura/eliminación de un documento verifica que el solicitante sea el propietario (o admin para eliminar) | v5.0.0-8.2.2 | Usuario B solicitando documento de A recibe 404 sin datos; enumerar ids 1-20 nunca devuelve `owner_id` ≠ B | `test_02`, `test_06`, `test_def01_*` |
| R2 | Las funciones administrativas solo son accesibles para el rol admin | v5.0.0-8.2.1 | `GET /admin/users` → 403 con rol user, 200 con admin | `test_05` |
| R3 | Las consultas a la BD con datos del cliente usan parámetros, nunca concatenación | v5.0.0-1.2.4 | Regla `sql-construido-con-cadenas` sin hallazgos en `app/`; cargas `' OR 1=1`, `UNION` no alteran resultados | `test_def02_*`, Semgrep |
| R4 | Los tokens se aceptan solo con firma válida del algoritmo permitido y dentro de su vigencia | v5.0.0-9.1.1, v5.0.0-9.2.1 | Token con otra clave, `alg=none` o expirado → 401 | `test_03`, `test_token_rechaza_algoritmo_none` |
| R5 | Las entradas se validan positivamente (tipo, longitud, catálogo, campos permitidos) | v5.0.0-2.2.1 | Clasificación fuera de catálogo, título > 100, campo extra `owner_id`, `q` con metacaracteres → 422 | `test_04` |

> Verificar el texto de cada requisito contra el CSV oficial de ASVS 5.0.0 (github.com/OWASP/ASVS, etiqueta v5.0.0) y citarlo con el formato `v5.0.0-<capítulo>.<sección>.<requisito>`.
