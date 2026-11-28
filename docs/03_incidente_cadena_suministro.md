# 3.2 e) Incidente de cadena de suministro: tj-actions/changed-files (CVE-2025-30066)

## Hechos
- **Fecha:** compromiso detectado el 14 de marzo de 2025; CVE publicado el 15/03/2025; CISA lo incorporó al catálogo KEV el 18/03/2025.
- **Componente:** acción de GitHub `tj-actions/changed-files` (usada para detectar archivos modificados en PR/commits); también `tj-actions/eslint-changed-files`.
- **Severidad:** CVSS 8.6; CWE-506 (código malicioso embebido).
- **Origen probable:** cadena en cascada — `tj-actions/eslint-changed-files` usaba `reviewdog/action-setup@v1`, comprometida en la misma ventana (CVE-2025-30154); el atacante obtuvo un Personal Access Token del bot de tj-actions.

## Mecanismo de compromiso
1. Con el PAT robado, el atacante modificó la mayoría de las **etiquetas de versión existentes** para que apuntaran a un commit malicioso.
2. Todo workflow que referenciaba la acción por etiqueta (`@v45`) ejecutó el código nuevo sin ningún cambio en el repositorio de la víctima.
3. El payload volcaba la memoria del proceso Runner.Worker, extraía secretos y los imprimía (doble Base64) en los **logs del job**. En repositorios públicos, cualquiera podía leer esos logs.

Lección: una etiqueta de Git es mutable; el `GITHUB_TOKEN` y los secretos del pipeline quedan al alcance de cualquier acción de terceros que se ejecute en el mismo job.

## Controles aplicados al proceso de este proyecto
| Control | Implementación en el repositorio | Riesgo que reduce |
|---|---|---|
| C1. Fijar acciones de terceros por SHA de commit inmutable | `scripts/pin_actions.sh` reemplaza `@vX` por `@<sha40>  # vX`; revisar cambios de SHA vía Dependabot/PR | Una etiqueta reescrita ya no cambia el código ejecutado |
| C2. Mínimo privilegio del token y no persistir credenciales | `permissions: contents: read` a nivel de workflow; `persist-credentials: false` en checkout; ningún secreto definido en el pipeline (el secreto JWT del DAST es efímero) | Aunque una acción sea maliciosa, no hay secretos valiosos ni permisos de escritura que robar |
| (complementario) Inventario y verificación | SBOM CycloneDX + pip-audit en cada ejecución; versiones `==` exigidas por OPA | Localizar rápidamente si un componente afectado está presente |

## Fuentes verificables
- CISA (18/03/2025). *Supply Chain Compromise of Third-Party GitHub Action, CVE-2025-30066*. https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-github-action-cve-2025-30066
- NIST NVD. *CVE-2025-30066 Detail*. https://nvd.nist.gov/vuln/detail/CVE-2025-30066
- Wiz Research. *GitHub Action tj-actions/changed-files supply chain attack (CVE-2025-30066)*. https://www.wiz.io/blog/github-action-tj-actions-changed-files-supply-chain-attack-cve-2025-30066
- tj-actions/changed-files, issue #2463. https://github.com/tj-actions/changed-files/issues/2463
