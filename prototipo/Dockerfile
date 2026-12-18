FROM python:3.13-slim

# Hugging Face Spaces corre el contenedor con el usuario 1000
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    TABPFN_ALLOW_CPU_LARGE_DATASET=1 \
    TABPFN_DISABLE_TELEMETRY=1 \
    PYTHONUNBUFFERED=1
WORKDIR $HOME/app

# PyTorch solo CPU (la imagen queda mucho más chica que con CUDA)
RUN pip install --no-cache-dir --user torch --index-url https://download.pytorch.org/whl/cpu
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY --chown=user . .
RUN python descargar_pesos.py

EXPOSE 7860
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
