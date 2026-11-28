# 3.7 Indicadores y decisión de liberación (plantilla)

> Cada celda debe salir de un archivo de `reports/` o de una ejecución de Actions. Indicar la fuente.
> Si un valor no pudo medirse, escribir "no medido" y explicar la limitación.

## Cobertura de pruebas respecto de los controles definidos
| Requisito | Prueba(s) | Resultado | Fuente |
|---|---|---|---|
| R1 · 8.2.2 | test_01, test_02, test_06, test_def01_* | | reports/junit.xml |
| R2 · 8.2.1 | test_05 | | |
| R3 · 1.2.4 | test_def02_*, regla Semgrep | | |
| R4 · 9.1.1/9.2.1 | test_03, test_token_rechaza_algoritmo_none | | |
| R5 · 2.2.1 | test_04 | | |
| **Total** | 5/5 requisitos con prueba automatizada | | |
| Cobertura de líneas de `app/` | pytest-cov | __ % | reports/coverage.xml |

## Hallazgos por categoría
| Categoría | Emitidos por herramienta | Confirmados (revisión técnica) | Falsos positivos / no aplica | Corregidos | Pendientes |
|---|---|---|---|---|---|
| Control de acceso (BOLA) | | 1 (DEF-01) | | 1 | 0 |
| Inyección | | 1 (DEF-02) | | 1 | 0 |
| SAST (Semgrep p/python) | | | | | |
| SCA (pip-audit) | | | | | |
| Imagen (Trivy) | | | | | |
| DAST (ZAP) | | | | | |
| IaC (Checkov) | insecure: __ fallidos | | | | secure: __ |

## Puertas de seguridad (última ejecución, commit `_______`)
| Puerta | Criterio | Resultado |
|---|---|---|
| B1 Pruebas | 0 fallos | |
| B2 Semgrep | 0 hallazgos ERROR | |
| B2 pip-audit | 0 vulnerabilidades sin excepción | |
| B2 Trivy | 0 HIGH/CRITICAL con parche | |
| B2 ZAP | 0 reglas FAIL | |
| B3 OPA | 0 deny (Dockerfile y dependencias) | |
| B3 Checkov | controles obligatorios aprobados | |

## Riesgos residuales y tratamiento
| Riesgo | Justificación | Tratamiento | Responsable / plazo |
|---|---|---|---|
| Sin límite de intentos en login (T6) | No implementado en el laboratorio | Mitigar: rate limiting en proxy/API antes de producción | |
| ZAP sin autenticar y solo pasivo | Cobertura DAST parcial | Aceptar con control compensatorio: pruebas automatizadas de autorización | |
| SQLite y secreto por variable de entorno | Diseño de laboratorio | Transferir a gestor de secretos y BD gestionada en producción | |
| Vulnerabilidades sin parche de la imagen base (Trivy) | | Aceptar temporalmente; reconstruir al publicarse parche | |

## Decisión
**[APROBAR / RECHAZAR / CONDICIONAR]** — fundamentar con: puertas superadas, hallazgos corregidos con retest, y condiciones (p. ej., "condicionado a implementar limitación de intentos de login y TLS en el proxy antes del despliegue").
