FROM python:3.12-slim

WORKDIR /app
ENV POETRY_VERSION=1.8.5
RUN pip install "poetry==$POETRY_VERSION"
COPY pyproject.toml poetry.lock* poetry.toml ./
RUN poetry install --only main --no-root
COPY app ./app
EXPOSE 8200
CMD ["poetry", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8200"]
