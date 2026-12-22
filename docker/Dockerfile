FROM python@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14

# Python 3.12.16. Versions match uv.lock.
RUN pip install --no-cache-dir numpy==2.5.5 scipy==1.18.1 numba==0.68.1

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=2 \
    OPENBLAS_NUM_THREADS=2 \
    NUMBA_NUM_THREADS=2 \
    NUMBA_CACHE_DIR=/tmp/numba \
    HOME=/tmp

COPY launcher.py /opt/launcher.py

USER 10001:10001
WORKDIR /work
ENTRYPOINT ["python", "/opt/launcher.py"]
