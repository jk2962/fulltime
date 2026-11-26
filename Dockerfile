# The pipeline in a container. The repo is mounted at /app (not copied), so
# run.forecast() sees the real .git for its SHA and clean-tree check and
# writes locks into the real forecasts/.
#   docker build -t fulltime .
#   docker run --rm -v "$PWD:/app" fulltime pipeline.run --check
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
WORKDIR /app
ENTRYPOINT ["python", "-m"]
