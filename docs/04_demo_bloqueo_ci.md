# 3.5 Demostración de dos ejecuciones: bloqueada → corregida

La rúbrica exige dos ejecuciones ligadas a commits identificables. Secuencia recomendada
(cada paso es un `git push` que dispara `security-pipeline`):

| # | Commit (mensaje sugerido) | Qué contiene | Resultado esperado del pipeline |
|---|---|---|---|
| 1 | `chore: proyecto inicial` | Repositorio tal como se entrega | ✅ Todas las verificaciones (si algo falla, es un hallazgo real: documentarlo y corregirlo) |
| 2 | `feat: atajo de lectura de documentos por id` (regresión deliberada en rama `demo/bola`) | En `app/repository.py::get_document_for_owner` la consulta queda `WHERE id = ?` sin `owner_id` | ❌ **Bloqueado** por B1 (`test_02`, `test_def01_*` fallan) y B2 (regla Semgrep BOLA, severidad ERROR) |
| 3 | `revert: restaurar filtro por propietario` | `git revert` del commit 2 | ✅ Todas las verificaciones completas |

Evidencia adicional ya obtenida en el repositorio de pruebas anterior (puede citarse como ejecuciones previas):
bloqueo por B3 (`deps.deny`: dependencias sin versión fija) y bloqueo por Trivy (CVE-2026-124851 en
libzstd1 y CVE-2025-47273 en setuptools), ambos corregidos después.

Comando para la regresión del paso 3:
```bash
git switch -c demo/bola
python - <<'EOF'   # ejecutar en Git Bash
import re, pathlib
p = pathlib.Path("app/repository.py"); s = p.read_text()
s = s.replace('"WHERE id = ? AND owner_id = ?",\n        (doc_id, owner_id),', '"WHERE id = ?",\n        (doc_id,),')
p.write_text(s)
EOF
git commit -am "feat: atajo de lectura de documentos por id" && git push -u origin demo/bola
# abrir Pull Request hacia main -> pipeline en rojo
git revert --no-edit HEAD && git push    # pipeline en verde en el mismo PR
```

## Evidencia a guardar en `evidencias/3.5/`
- Captura de la lista de ejecuciones (Actions) mostrando ❌ y ✅ con el SHA corto de cada commit.
- Captura del paso que falló con el mensaje `::error::` y del resumen de advertencias `::warning::`.
- `git log --oneline --graph` y los enlaces a cada ejecución (`https://github.com/<usuario>/<repo>/actions/runs/<id>`).
- Artefactos descargados de cada ejecución (reportes).

> Protección de rama: en *Settings → Branches → main* exigir que los checks del workflow pasen antes de fusionar; así el bloqueo es efectivo y no solo informativo.
