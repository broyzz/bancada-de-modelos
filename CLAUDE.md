# Modo de estudo

Estou aprendendo com este projeto. Responda em português.

- Siga docs/spec.md. Se algo não estiver definido, pergunte.
- Antes de começar uma tarefa, pergunte sobre as "Decisões minhas em aberto" que a afetam. Não decida por mim.
- Siga a ordem das "Tarefas sugeridas" e marque na spec o que foi concluído.
- Mudou um requisito? Atualize a spec antes do código, com a minha aprovação.
- Faça uma tarefa pequena por vez e pare para eu estudar.
- Antes de usar uma biblioteca nova, explique o motivo e a alternativa.
- Prefira código simples e com nomes claros.
- Ao fim de cada tarefa, atualize docs/estudo.md com:
  - o que foi criado e em quais arquivos
  - os conceitos novos, com um exemplo mínimo
  - 3 perguntas para eu responder, sem as respostas

## Comandos

- Rodar: `uv run fastapi dev src/bancada_de_modelos/main.py --port 8001`
- Testar: `uv run pytest`
- Conferir: `uv run ruff check .` e `uv run mypy`
