# syntax=docker/dockerfile:1
# Imagen base: python:3.12-slim (Debian slim). Justificación: imagen oficial con mantenimiento
# activo y parches de seguridad, mucho menor superficie que python:3.12 completa, y compatible
# con wheels manylinux (Alpine/musl obligaría a compilar dependencias).
# Recomendado: fijar por digest ->  FROM python:3.12-slim@sha256:<digest>
#   (obtener con: docker buildx imagetools inspect python:3.12-slim)

# ---------- Etapa 1: construcción del entorno virtual ----------
FROM python:3.12-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --upgrade pip \
 && /opt/venv/bin/pip install -r requirements.txt

# ---------- Etapa 2: ejecución mínima ----------
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Remediación CVE-2026-124851 (libzstd1): actualizaciones de seguridad de Debian.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/venv /opt/venv

# Endurecimiento: la imagen de ejecución no necesita herramientas de empaquetado.
#  - CVE-2025-47273: setuptools 70.3.0 viene incluido dentro de pip 25.0.1 (pkg_resources),
#    declarado en el SBOM del wheel de respaldo de ensurepip. Se eliminan pip, setuptools,
#    wheel y los wheels de ensurepip.
RUN /opt/venv/bin/python -m pip uninstall -y setuptools wheel pip || true; \
    /usr/local/bin/python -m pip uninstall -y setuptools wheel pip || true; \
    echo "== Archivos de empaquetado eliminados de la imagen =="; \
    find / -xdev \( -name '*.whl' -o -name 'setuptools*' -o -name 'pip-*.dist-info' \
         -o -name '_distutils_hack' -o -name 'distutils-precedence.pth' \) \
         -not -path '/proc/*' -print -exec rm -rf {} + 2>/dev/null || true; \
    rm -rf /usr/local/lib/python3.12/ensurepip/_bundled /usr/local/bin/pip*; \
    echo "== Fin de la limpieza =="

ENV PATH="/opt/venv/bin:$PATH" \
    APP_ENV=production APP_DB_PATH=/tmp/app.db
# Usuario sin privilegios, sin shell de login y sin directorio home
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
WORKDIR /srv
# Solo el código de la versión corregida (vulnerable_app y tests excluidos por .dockerignore)
COPY --chown=root:root app/ ./app/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else 1)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]