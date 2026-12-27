# Bancada de Modelos

[![CI](https://github.com/broyzz/bancada-de-modelos/actions/workflows/ci.yml/badge.svg)](https://github.com/broyzz/bancada-de-modelos/actions/workflows/ci.yml)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](pyproject.toml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green.svg)](LICENSE)

API que envia a mesma nota fiscal a vários modelos de IA e compara acerto, tempo e custo, para escolher o modelo com base em números.

Funciona com o **Gemini** (nuvem, camada gratuita) e com o **Ollama** (modelos locais). É um projeto de estudo, feito com Python, FastAPI e Pydantic.

> **In English:** an API that sends the same invoice to several LLMs, cloud and local, and compares accuracy, latency and cost, so the model is chosen by numbers instead of reputation. Python, FastAPI and Pydantic, with validated output, retry on invalid answers and streaming.

## O problema

Equipes escolhem o modelo de IA pela fama e podem pagar caro sem saber se um menor bastaria. Aqui, todos recebem a mesma tarefa: extrair fornecedor, CNPJ, data e valor de uma nota fiscal. A resposta é validada e medida do mesmo jeito para cada um.

**Situação:** a API e a avaliação estão prontas. O modelo local `gemma3:1b` já foi medido, e os números estão em [Avaliação](#avaliação). A medição do Gemini **ainda falta**, por causa dos limites da camada gratuita.

## Como funciona

```mermaid
flowchart LR
    U[Nota em texto ou imagem] --> A[API FastAPI]
    A --> C[Comparador<br>até 5 chamadas simultâneas]
    C --> G[Gemini<br>nuvem]
    C --> O[Ollama<br>local, só texto]
    G & O --> V{Formato válido?}
    V -- sim --> M[Tempo, tokens e custo]
    V -- "não, 1ª vez" --> R[Nova tentativa<br>com o erro no pedido]
    R --> V
    V -- "não, 2ª vez" --> M
    M --> S[Um resultado por modelo]
```

## Início rápido

**1. Instale o [Git](https://git-scm.com/downloads) e o [uv](https://docs.astral.sh/uv/getting-started/installation/).** O uv baixa o Python 3.13 se você não tiver.

**2. Baixe o projeto e inicie:**

```bash
git clone https://github.com/broyzz/bancada-de-modelos
cd bancada-de-modelos
uv run start.py
```

O `start.py` instala as dependências, cria o arquivo `.env`, mostra o que falta configurar e inicia a API.

**3. Configure pelo menos um modelo:**

| Opção | O que fazer |
|-------|-------------|
| Gemini | Crie uma chave no [Google AI Studio](https://aistudio.google.com/apikey) e coloque em `GEMINI_API_KEY` no `.env` |
| Ollama | Instale o [Ollama](https://ollama.com), rode `ollama pull gemma3:1b` e coloque `MODELO_PADRAO=gemma3:1b` no `.env` |

Se preferir não instalar o Ollama, rode-o no Docker (sem placa NVIDIA, tire o `--gpus all`):

```bash
docker run -d --name ollama --gpus all -p 127.0.0.1:11434:11434 -v ollama:/root/.ollama ollama/ollama
docker exec ollama ollama pull gemma3:1b
```

Com os dois configurados, dá para comparar nuvem e local.

**4. Reinicie** com `Ctrl+C` e `uv run start.py`. Depois abra <http://localhost:8001/docs>, escolha uma rota e clique em **Try it out**.

## Comandos

| Comando | O que faz |
|---------|-----------|
| `uv run start.py` | Inicia a API na porta 8001 |
| `uv run start.py --porta 9000` | Inicia em outra porta |
| `uv run start.py verificar` | Mostra quais modelos estão configurados |
| `uv run start.py avaliar` | Avalia o modelo padrão com 20 notas |
| `uv run start.py avaliar --modelos gemini-3.6-flash,gemma3:1b` | Compara os modelos escolhidos |
| `uv run start.py testar` | Roda formatação, lint, tipos e testes |

Os testes usam modelos simulados: não precisam de chave e não chamam nenhuma API.

## Rotas

| Rota | O que faz |
|------|-----------|
| `GET /health` | Confirma que a API está no ar |
| `POST /comparacoes` | Extrai os dados de um texto com um ou mais modelos |
| `POST /comparacoes/imagem` | Faz o mesmo com a imagem de uma nota (só Gemini) |
| `POST /respostas/stream` | Envia a resposta aos poucos |

Se nenhum modelo for informado, a API usa o `MODELO_PADRAO`. Os exemplos abaixo são para Bash; no Windows, é mais fácil usar a página `/docs`.

### Comparar modelos

```bash
curl -X POST http://localhost:8001/comparacoes \
  -H "Content-Type: application/json" \
  -d '{"texto": "NF Papelaria Modelo\nCNPJ: 12.345.678/0001-90\nData: 2024-03-15\nTotal: R$150,00", "modelos": ["gemini-3.6-flash", "gemma3:1b"]}'
```

A resposta traz um item por modelo. Exemplo ilustrativo de um item:

```json
{
  "modelo": "gemini-3.6-flash",
  "nota": {"fornecedor": "Papelaria Modelo", "cnpj": "12.345.678/0001-90", "data": "2024-03-15", "valor": "150.00"},
  "tentativas": 1,
  "erro": null,
  "medicao": {"tempo_segundos": 1.2, "tokens_entrada": 150, "tokens_saida": 45, "custo": "0.000562"}
}
```

Se um modelo falhar, `erro` explica o motivo e os outros resultados são devolvidos normalmente.

### Enviar uma imagem

```bash
curl -X POST http://localhost:8001/comparacoes/imagem \
  -F "imagem=@nota_ficticia.jpg" \
  -F "modelos=gemini-3.6-flash"
```

### Receber aos poucos

```bash
curl -i -N -X POST http://localhost:8001/respostas/stream \
  -H "Content-Type: application/json" \
  -d '{"texto": "NF Papelaria Modelo, CNPJ 12.345.678/0001-90, 15/03/2024, R$150,00"}'
```

O cabeçalho `X-Tempo-Primeiro-Trecho` traz os segundos até o primeiro trecho.

## Configuração

Variáveis do arquivo `.env`:

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `GEMINI_API_KEY` | vazio | Chave do Gemini. Só é necessária para usar o Gemini |
| `OLLAMA_URL` | `http://localhost:11434` | Endereço do Ollama |
| `MODELO_PADRAO` | `gemini-3.6-flash` | Modelo usado quando nenhum é informado |
| `PAUSA_GEMINI_SEGUNDOS` | `6` | Pausa entre as notas na avaliação com o Gemini |

Nomes com `gemini` usam o Gemini. Qualquer outro nome é enviado ao Ollama.

## Avaliação

O comando `avaliar` usa as 20 notas fictícias de `data/notas_avaliacao.json` e gera uma tabela com o acerto de cada campo (fornecedor, CNPJ, data e valor), respostas em formato inválido, falhas na chamada, tempo mediano e custo simulado por 100 notas.

Medido em 27/12/2026, com o Ollama 0.40.26 no Docker e uma GTX 1650. São duas rodadas, porque as respostas do modelo variam:

| Métrica | gemma3:1b, rodada 1 | gemma3:1b, rodada 2 | Gemini |
| --- | --- | --- | --- |
| fornecedor | 16/20 | 14/20 | ainda não medido |
| cnpj | 16/20 | 15/20 | ainda não medido |
| data | 16/20 | 15/20 | ainda não medido |
| valor | 16/20 | 15/20 | ainda não medido |
| formato inválido | 4/20 | 5/20 | ainda não medido |
| falhas na chamada | 0/20 | 0/20 | ainda não medido |
| tempo mediano | 3,37 s | 3,49 s | ainda não medido |

- **O modelo local erra mais no formato do que na leitura.** Quando o JSON é válido, os campos quase sempre estão certos. Nas falhas, ele troca o nome das chaves, copia o formato do CNPJ do pedido ou corta o JSON.
- **Limite gratuito do Gemini:** em 27/12/2026, o `gemini-3.6-flash` aceitava só 20 chamadas por dia. Com uma nova tentativa, as 20 notas já passam disso.
- **Sobrecarga (503) e limite por minuto (429)** são repetidos até 5 vezes, e a espera não entra no tempo medido.

## Decisões principais

- **Chamada direta aos modelos, sem LangChain.** O objetivo é entender e medir cada chamada, sem uma camada no meio.
- **Resposta validada com Pydantic.** Um valor negativo ou uma data impossível conta como formato inválido.
- **Uma única nova tentativa, com o erro no pedido.** Dá ao modelo a chance de corrigir, e os tokens das duas chamadas entram no custo.
- **Um modelo que falha não derruba os outros.** O erro volta no item dele, e a comparação continua.
- **Tokens de raciocínio entram no custo do Gemini**, porque são cobrados como saída.

## Limitações

- São só 20 notas, fictícias e em texto. O resultado serve para comparar modelos nesta tarefa, não em outras.
- A imagem só funciona com o Gemini e não entra na avaliação.
- O tempo do Ollama depende do seu computador, então não é comparável entre máquinas.
- A API não tem login e deve ficar no seu computador.

## Custo e privacidade

- **Ollama:** roda no seu computador, sem chave e sem cobrança.
- **Gemini:** para usar só a camada gratuita, crie a chave em um projeto **sem conta de faturamento vinculada**. O código não consegue verificar isso.
- **Custo exibido:** simula o preço da camada paga, para comparar modelos. Não é uma cobrança. Os preços ficam em `precos.json`, com a data da consulta.
- **Dados:** use só notas fictícias. Na camada gratuita, o Google pode usar o conteúdo enviado para melhorar seus produtos.
- **Chave:** fica no `.env`, que o Git ignora. Nunca a publique.
- **Acesso:** a API não tem login. Use-a só no seu computador.

## Problemas comuns

| Sintoma | Solução |
|---------|---------|
| `uv` não é reconhecido | Feche e abra o terminal depois de instalar |
| Porta 8001 em uso | `uv run start.py --porta 9000` |
| Ollama sem resposta | Abra o Ollama e confira com `uv run start.py verificar` |
| Erro 404 do Ollama | O modelo não foi baixado. Rode `ollama pull gemma3:1b` |
| Erro 503 do Gemini | Serviço sobrecarregado. A avaliação espera e tenta de novo; na API, repita o pedido |
| Erro 429 do Gemini | Limite gratuito atingido. Aumente `PAUSA_GEMINI_SEGUNDOS` ou veja seus limites no [AI Studio](https://aistudio.google.com/rate-limit) |
| Erro de chave inválida | Confira `GEMINI_API_KEY` no `.env` e reinicie |

## Conceitos e onde aparecem

| Conceito | Arquivo |
|----------|---------|
| Saída estruturada e validação | [nota.py](src/bancada_de_modelos/nota.py) |
| Integração com Gemini e Ollama, nova tentativa e imagem | [extrator.py](src/bancada_de_modelos/extrator.py) |
| Chamadas simultâneas com limite | [comparador.py](src/bancada_de_modelos/comparador.py) |
| Streaming e tempo até o primeiro trecho | [main.py](src/bancada_de_modelos/main.py) |
| Tempo, tokens e custo | [medicao.py](src/bancada_de_modelos/medicao.py), [precos.json](src/bancada_de_modelos/precos.json) |
| Avaliação com respostas conferidas | [avaliar.py](src/bancada_de_modelos/avaliar.py), [notas_avaliacao.json](data/notas_avaliacao.json) |
| Integração contínua | [ci.yml](.github/workflows/ci.yml) |

## Estrutura

```
start.py                      # inicia a API e roda os outros comandos
src/bancada_de_modelos/
├── main.py                   # rotas da API
├── extrator.py               # chamadas aos modelos, nova tentativa e streaming
├── comparador.py             # comparação simultânea
├── nota.py                   # formato e validação da nota
├── medicao.py                # tempo, tokens e custo
├── avaliar.py                # tabela comparativa
├── config.py                 # leitura do .env
└── precos.json               # preços por modelo
data/notas_avaliacao.json     # 20 notas fictícias com a resposta esperada
tests/                        # testes automáticos
docs/                         # especificação
```

## Licença

[MIT](LICENSE). Você pode usar, modificar e distribuir o código, mantendo o aviso de autoria.
