# 3.5 Demostración de dos ejecuciones: bloqueada → corregida

La rúbrica exige dos ejecuciones ligadas a commits identificables. Secuencia recomendada
(cada paso es un `git push` que dispara `security-pipeline`):

| # | Commit (mensaje sugerido) | Qué contiene | Resultado esperado del pipeline |
|---|---|---|---|
| 1 | `chore: proyecto inicial con dependencias sin fijar` | Repositorio tal como se entrega, con `requirements.txt` placeholder (sin `==`) | ❌ **Bloqueado** por B3: `deps.deny` "Dependencia sin versión fija" (job *Políticas*) |
| 2 | `fix(deps): fijar versiones con pip freeze` | `requirements.txt` generado con `pip freeze` | Debe avanzar B3 de dependencias. Si pip-audit encuentra CVE reales, quedará bloqueado por B2: documentar y actualizar la versión |
| 3 | `feat: atajo de lectura de documentos por id` (regresión deliberada en rama `demo/bola`) | En `app/repository.py::get_document_for_owner` cambiar la consulta a `WHERE id = ?` y quitar `owner_id` de los parámetros | ❌ **Bloqueado** por B1 (`test_02`, `test_def01_*` fallan) y B2 (regla Semgrep BOLA, severidad ERROR) |
| 4 | `revert: restaurar filtro por propietario` | Revertir el cambio (`git revert <sha3>`) | ✅ Todas las verificaciones completas |

Comando para la regresión del paso 3:
```bash
git switch -c demo/bola
python - <<'EOF'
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
