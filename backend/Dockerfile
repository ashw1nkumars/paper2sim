# Build the v3d CLI (the owner's SDF modelling engine) at a pinned revision.
FROM rust:1-slim AS v3d
RUN cargo install --locked --root /out \
    --git https://github.com/ashw1nkumars/v3dprinter \
    --rev 08ce7c059928f80ae6124e6a827239db70812817 v3d-cli

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# libgomp1 is needed at runtime by the numpy/scipy BLAS wheels.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=v3d /out/bin/v3d /usr/local/bin/v3d

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements-dev.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
