# Bancada de Modelos

[![CI](https://github.com/broyzz/bancada-de-modelos/actions/workflows/ci.yml/badge.svg)](https://github.com/broyzz/bancada-de-modelos/actions/workflows/ci.yml)

API que envia a mesma nota fiscal a vários modelos de IA e compara acerto, tempo e custo, para escolher o modelo com base em números.

Funciona com o **Gemini** (nuvem, camada gratuita) e com o **Ollama** (modelos locais). É um projeto de estudo, feito com Python, FastAPI e Pydantic.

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
  "medicao": {"tempo_segundos": 1.2, "tokens_entrada": 150, "tokens_saida": 45, "custo": "0.000563"}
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

> A tabela com resultados de modelos reais ainda será publicada aqui.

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
| Erro 429 do Gemini | Limite gratuito atingido. Aumente `PAUSA_GEMINI_SEGUNDOS` ou veja seus limites no [AI Studio](https://aistudio.google.com/rate-limit) |
| Erro de chave inválida | Confira `GEMINI_API_KEY` no `.env` e reinicie |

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
docs/                         # especificação e diário de estudo
```

## Licença

[MIT](LICENSE). Você pode usar, modificar e distribuir o código, mantendo o aviso de autoria.
