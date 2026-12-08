FROM python:3.12.16-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CERRADURA_SALUD=/tmp/cerradura-conectada

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY simulador.py ./

# Sano mientras está conectado al bróker (el simulador crea el archivo al conectar
# y lo borra al desconectar).
HEALTHCHECK --interval=2s --timeout=2s --start-period=5s --retries=15 \
    CMD ["sh", "-c", "test -f \"$CERRADURA_SALUD\""]

CMD ["python", "simulador.py"]
