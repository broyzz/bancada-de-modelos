# Bancada de Modelos

Envia a mesma tarefa a vários modelos de IA e compara acerto, tempo e custo — para escolher com base em números, não em fama.

## O que faz

- **Extração**: recebe o texto de uma nota fiscal e devolve fornecedor, CNPJ, data e valor validados.
- **Comparação simultânea**: envia a mesma tarefa a dois ou mais modelos ao mesmo tempo.
- **Retry automático**: se a resposta vier em formato inválido, tenta novamente com o erro no prompt.
- **Medição**: registra tempo, tokens e custo estimado de cada chamada.
- **Modelo local**: funciona com Ollama (ex: `gemma3:1b`) sem mudar código — só a configuração.
- **Streaming**: rota que mostra a resposta aos poucos e mede o tempo até o primeiro trecho.
- **Imagem**: extrai os mesmos campos de uma foto de nota fiscal (requer modelo com visão).
- **Avaliação**: roda um conjunto de 20 notas conferidas e gera tabela comparativa em Markdown.

## Pré-requisitos

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- Chave de API do Gemini (para modelos de nuvem)
- [Ollama](https://ollama.ai) com `gemma3:1b` instalado (para modelo local)

## Uso gratuito

- **Ollama**: roda no seu computador, sem chave e sem cobrança.
- **Gemini**: crie a chave no [Google AI Studio](https://aistudio.google.com/apikey) em um projeto **sem conta de faturamento vinculada**. Ao passar do limite gratuito, as chamadas falham com erro de limite. O código não consegue verificar se o projeto tem faturamento: confira no AI Studio.
- **Custo exibido**: simula o preço da camada paga, para comparar modelos. Não é uma cobrança.
- **Limites**: variam por projeto e aparecem no [painel do AI Studio](https://aistudio.google.com/rate-limit). Se houver falhas por limite, aumente `PAUSA_GEMINI_SEGUNDOS`.
- **Privacidade**: na camada gratuita, o Google pode usar o conteúdo enviado para melhorar seus produtos. Envie só notas fictícias.

## Instalação

```bash
git clone https://github.com/broyzz/bancada-de-modelos
cd bancada-de-modelos
uv sync
cp .env.example .env
# edite .env e adicione sua GEMINI_API_KEY
```

## Configuração

Variáveis em `.env`:

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `GEMINI_API_KEY` | _(obrigatório para nuvem)_ | Chave da API Gemini |
| `OLLAMA_URL` | `http://localhost:11434` | URL do servidor Ollama |
| `MODELO_PADRAO` | `gemini-3.6-flash` | Modelo usado quando nenhum é especificado |
| `PAUSA_GEMINI_SEGUNDOS` | `6` | Pausa entre as notas na avaliação com Gemini |

Para trocar para o modelo local, basta alterar `MODELO_PADRAO=gemma3:1b` — nenhum código muda.

## Como usar

### Rodar o servidor

```bash
uv run fastapi dev src/bancada_de_modelos/main.py --port 8001
```

### Comparar modelos via API

```bash
curl -X POST http://localhost:8001/comparacoes \
  -H "Content-Type: application/json" \
  -d '{"texto": "NF Papelaria Modelo\nCNPJ: 12.345.678/0001-90\nData: 2024-03-15\nTotal: R$150,00", "modelos": ["gemini-3.6-flash"]}'
```

Resposta (uma entrada por modelo):

```json
[
  {
    "modelo": "gemini-3.6-flash",
    "nota": {"fornecedor": "Papelaria Modelo", "cnpj": "12.345.678/0001-90", "data": "2024-03-15", "valor": "150.00"},
    "tentativas": 1,
    "erro": null,
    "medicao": {"tempo_segundos": 1.2, "tokens_entrada": 150, "tokens_saida": 45, "custo": "0.000563"}
  }
]
```

### Streaming

```bash
curl -i -N -X POST http://localhost:8001/respostas/stream \
  -H "Content-Type: application/json" \
  -d '{"texto": "...", "modelo": "gemini-3.6-flash"}'
```

O cabeçalho `X-Tempo-Primeiro-Trecho` traz os segundos até o primeiro trecho.

### Extração por imagem

```bash
curl -X POST http://localhost:8001/comparacoes/imagem \
  -F "imagem=@nota_fiscal.jpg" \
  -F "modelos=gemini-3.6-flash"
```

### Tabela de avaliação

```bash
# modelo padrão
uv run python -m bancada_de_modelos.avaliar

# múltiplos modelos
uv run python -m bancada_de_modelos.avaliar gemini-3.6-flash,gemini-3.5-flash-lite
```

Exemplo do formato (números ilustrativos, não são uma medição real):

| Métrica | gemini-3.6-flash |
| --- | --- |
| fornecedor | 18/20 |
| cnpj | 15/20 |
| data | 20/20 |
| valor | 19/20 |
| formato inválido | 1/20 |
| falhas na chamada | 0/20 |
| tempo mediano | 1.2 s |
| custo/100 notas (simulado) | $0.05 |

## Testes

```bash
uv run pytest
uv run ruff check .
uv run mypy
```

Os testes usam modelos simulados (mocks) e não consomem créditos de API.

## Estrutura

```
src/bancada_de_modelos/
├── nota.py        # modelo NotaFiscal (Pydantic)
├── extrator.py    # extração, retry, streaming, imagem
├── comparador.py  # comparação concorrente com semáforo
├── medicao.py     # tempo, tokens e custo
├── precos.json    # tabela de preços por modelo (atualizar periodicamente)
├── avaliar.py     # script CLI de avaliação
├── config.py      # settings via .env
└── main.py        # rotas FastAPI
data/
└── notas_avaliacao.json  # 20 notas fictícias conferidas
```

## Notas importantes

- Use apenas notas **fictícias**. Nunca envie documentos reais.
- Atualize `precos.json` periodicamente — os preços dos modelos mudam.
- Os testes são todos com mocks e não gastam dinheiro.
