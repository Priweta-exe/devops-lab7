FROM python:3.12-slim
WORKDIR /app

RUN pip install --no-cache-dir pdm

# файлы pdm (README нужен для сборки пакета)
COPY pyproject.toml pdm.lock README.md ./
# исходный код
COPY src/ ./src/

RUN pdm install --prod

# pdm ставит всё в /app/.venv
ENV PATH="/app/.venv/bin:$PATH"

ENTRYPOINT ["python", "-m", "user_backend"]
