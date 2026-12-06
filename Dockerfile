FROM python:3.12.8-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY sample_data ./sample_data
RUN python -m pip install --no-cache-dir --no-deps .
CMD ["bond-engine", "sample_data/evaluation.json"]
