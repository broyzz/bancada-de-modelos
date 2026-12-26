# bancada-de-modelos

Descreva em uma frase o problema que este projeto resolve.

## Como rodar

```powershell
uv sync
Copy-Item .env.example .env
uv run fastapi dev src/bancada_de_modelos/main.py --port 8001
```

## Qualidade

```powershell
uv run pytest
uv run ruff check .
uv run mypy
```
