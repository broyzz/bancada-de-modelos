# Diário de estudo: bancada-de-modelos

O Claude atualiza este arquivo ao fim de cada tarefa.

## Minhas fichas

Preencha com suas palavras e copie o bloco para cada conceito novo.

### [Conceito]
- O que é, em uma frase:
- Que problema resolve:
- Onde usei:
- O que acontece quando dá errado:
- Quando eu não usaria:
- Minha dúvida:

### Tarefa 2 — Chamada direta a um modelo e validação

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/extrator.py` — função `extrair(texto, modelo)` que chama Gemini ou Ollama e valida a resposta
- `src/bancada_de_modelos/config.py` — adicionados `gemini_api_key`, `ollama_url` e `modelo_padrao`
- `tests/test_extrator.py` — 5 testes com mocks das chamadas de API

**Conceitos novos:**

#### unittest.mock.patch
- O que é: substitui temporariamente uma função por um objeto controlável durante o teste.
- Que problema resolve: permite testar código que chama APIs externas sem fazer chamadas reais.
- Onde usei: `patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_NOTA_JSON)` evita chamar o Gemini.
- O que acontece quando dá errado: se o nome do caminho estiver errado, o mock não é aplicado e o teste chama a função real.
- Quando eu não usaria: quando quero testar a integração real (testes de integração).
- Minha dúvida:

```python
from unittest.mock import patch

with patch("modulo.funcao", return_value="resposta simulada"):
    resultado = funcao_que_chama_modulo()
# fora do `with`, a função original é restaurada
```

#### Importação lazy (dentro da função)
- O que é: importar uma biblioteca somente quando a função que a usa é chamada.
- Que problema resolve: evita que testes quebrem ao importar o módulo quando a biblioteca não está instalada ou não precisa ser carregada.
- Onde usei: `from google import genai` dentro de `_chamar_gemini` — testes que mocam `_chamar_gemini` nunca chegam nessa linha.
- O que acontece quando dá errado: se a biblioteca não estiver instalada e a função for chamada sem mock, importa o erro na hora da chamada.
- Quando eu não usaria: quando a biblioteca é usada por toda a aplicação e o custo de importação importa.
- Minha dúvida:

```python
def _chamar_gemini(prompt: str, modelo: str) -> str:
    from google import genai  # importado só quando esta função é chamada

    ...
```

---

**3 perguntas para você responder:**

1. Por que mocamos `_chamar_modelo` em vez de `_chamar_gemini` diretamente nos primeiros testes?
2. Se eu mudar `GEMINI_API_KEY` no `.env` mas o teste usa mock, o teste usa a chave real? Por quê?
3. O que acontece se o modelo retornar um JSON válido mas com um campo a mais que não existe no `NotaFiscal`?

### Tarefa 3 — Nova tentativa e tratamento de erros

**Arquivos modificados:**
- `src/bancada_de_modelos/extrator.py` — adicionado `ResultadoExtracao`, lógica de retry e segundo prompt de correção
- `tests/test_extrator.py` — testes reescritos para o novo retorno; 3 novos testes de retry

**Conceitos novos:**

#### try/except em sequência (retry pattern)
- O que é: capturar um erro, tentar uma alternativa e só reportar falha se a alternativa também falhar.
- Que problema resolve: recupera automaticamente de respostas mal formatadas sem expor o erro ao usuário.
- Onde usei: `extrair` tenta parsear a resposta; se falhar, chama o modelo novamente com o erro no prompt.
- O que acontece quando dá errado: se a segunda tentativa também falhar, `ResultadoExtracao.erro` guarda a mensagem e `nota` fica `None`.
- Quando eu não usaria: quando um erro significa dado corrompido que não tem conserto (ex: timeout de rede).
- Minha dúvida:

```python
try:
    nota = _parsear_nota(resposta)
    return ResultadoExtracao(nota=nota, tentativas=1)
except (ValidationError, json.JSONDecodeError) as exc:
    resposta2 = _chamar_modelo(prompt_com_erro, modelo)
    try:
        nota = _parsear_nota(resposta2)
        return ResultadoExtracao(nota=nota, tentativas=2)
    except (ValidationError, json.JSONDecodeError) as exc2:
        return ResultadoExtracao(nota=None, tentativas=2, erro=str(exc2))
```

#### mock.side_effect com lista
- O que é: faz um mock retornar valores diferentes em chamadas consecutivas.
- Que problema resolve: simula o comportamento de uma função que é chamada mais de uma vez com resultados diferentes.
- Onde usei: `side_effect=[_NOTA_INVALIDA_JSON, _NOTA_JSON]` — primeira chamada retorna inválido, segunda retorna válido.
- O que acontece quando dá errado: se a função for chamada mais vezes do que tem itens na lista, levanta `StopIteration`.
- Quando eu não usaria: quando todas as chamadas devem retornar o mesmo valor — prefira `return_value`.
- Minha dúvida:

```python
with patch("modulo.funcao", side_effect=["resposta 1", "resposta 2"]):
    r1 = funcao()  # → "resposta 1"
    r2 = funcao()  # → "resposta 2"
```

---

**3 perguntas para você responder:**

1. Por que capturamos `(ValidationError, ValueError, json.JSONDecodeError)` juntos em vez de só `Exception`?
2. Se o modelo retornar o mesmo JSON inválido nas duas tentativas, o que `resultado.tentativas` vai ter?
3. O que é `str(exc)` e por que passamos isso para o segundo prompt?

### Tarefa 4 — Comparação simultânea e rota da API

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/comparador.py` — função `comparar(texto, modelos, limite)` com asyncio e Semaphore
- `src/bancada_de_modelos/main.py` — rota `POST /comparacoes`
- `tests/test_comparador.py` — 4 testes de concorrência e tolerância a falhas
- `tests/test_main.py` — teste da rota HTTP

**Conceitos novos:**

#### asyncio.gather + asyncio.to_thread
- O que é: `gather` executa várias corrotinas ao mesmo tempo; `to_thread` roda uma função síncrona em uma thread separada sem bloquear o event loop.
- Que problema resolve: permite chamar vários modelos em paralelo sem esperar um terminar para começar o próximo.
- Onde usei: `asyncio.gather(*[_chamar(m) for m in modelos])` dispara todas as chamadas ao mesmo tempo.
- O que acontece quando dá errado: com `return_exceptions=True`, erros viram objetos `BaseException` na lista de resultados em vez de cancelar tudo.
- Quando eu não usaria: quando as tarefas dependem umas das outras (ex: usar o resultado do modelo A no modelo B).
- Minha dúvida:

```python
import asyncio


async def buscar(id: int) -> str:
    return await asyncio.to_thread(funcao_sincrona, id)


resultados = await asyncio.gather(buscar(1), buscar(2), buscar(3))
# os 3 começam ao mesmo tempo
```

#### asyncio.Semaphore
- O que é: um contador que limita quantas corrotinas podem estar dentro de um bloco `async with` ao mesmo tempo.
- Que problema resolve: evita disparar 100 chamadas simultâneas quando a API aceita só 5 por vez.
- Onde usei: `semaforo = asyncio.Semaphore(limite)` antes do gather; cada `_chamar` aguarda a vez.
- O que acontece quando dá errado: se o limite for muito baixo, as chamadas ficam na fila e o tempo total aumenta.
- Quando eu não usaria: quando não há limite externo a respeitar.
- Minha dúvida:

```python
semaforo = asyncio.Semaphore(2)  # máximo 2 simultâneas


async def tarefa(i: int):
    async with semaforo:  # aguarda vez se já houver 2 ativas
        await asyncio.sleep(1)
```

---

**3 perguntas para você responder:**

1. Por que `asyncio.to_thread` é necessário se a função `extrair` já existe? O que aconteceria sem ele?
2. Com `limite=2` e 10 modelos, quantas "rodadas" de chamadas acontecem no mínimo?
3. O que `return_exceptions=True` muda no comportamento de `asyncio.gather`?

### Tarefa 5 — Medição de tempo, tokens e custo

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/medicao.py` — modelo `Medicao` e função `calcular_custo`
- `src/bancada_de_modelos/precos.json` — tabela de preços por modelo (atualizar conforme necessário)
- `src/bancada_de_modelos/extrator.py` — `_chamar_modelo` agora retorna `(texto, tokens_in, tokens_out)`; `extrair` preenche `ResultadoExtracao.medicao`
- `tests/test_extrator.py` — mocks atualizados para a nova assinatura em tupla
- `tests/test_medicao.py` — 4 testes de custo e modelo ausente

**Conceitos novos:**

#### Decimal vs float para dinheiro
- O que é: `Decimal` representa números com precisão exata; `float` usa ponto flutuante binário com erros de arredondamento.
- Que problema resolve: evita imprecisões como `0.1 + 0.2 = 0.30000000000000004` em cálculos financeiros.
- Onde usei: `Medicao.custo` e todos os cálculos de preço usam `Decimal`.
- O que acontece quando dá errado: com `float`, centavos podem aparecer ou desaparecer em totais.
- Quando eu não usaria: em cálculos científicos onde `float` já é preciso o suficiente.
- Minha dúvida:

```python
from decimal import Decimal

# Errado para dinheiro:
0.1 + 0.2  # → 0.30000000000000004
# Correto:
Decimal("0.1") + Decimal("0.2")  # → Decimal("0.3")
```

#### time.perf_counter
- O que é: cronômetro de alta resolução para medir duração de trechos de código.
- Que problema resolve: `time.time()` pode sofrer ajustes do sistema operacional; `perf_counter` é monotônico e preciso.
- Onde usei: `inicio = time.perf_counter()` antes das chamadas; `time.perf_counter() - inicio` depois.
- O que acontece quando dá errado: se o código lançar exceção entre o início e o fim, a medição pode não acontecer.
- Quando eu não usaria: para converter para horário real do dia (use `time.time()` nesse caso).
- Minha dúvida:

```python
import time

inicio = time.perf_counter()
resultado = funcao_lenta()
duracao = time.perf_counter() - inicio  # em segundos, alta precisão
```

---

**3 perguntas para você responder:**

1. Por que `_chamar_modelo` retorna uma tupla de 3 elementos em vez de um objeto dedicado?
2. O que `calcular_custo` retorna quando o modelo é Ollama (local)? Por quê?
3. Se uma nota precisar de 2 tentativas, os tokens das duas chamadas são somados ou só o da segunda conta?

### Tarefa 6 — Modelo local (Ollama)

**Arquivos criados:**
- `tests/test_modelo_local.py` — 4 testes que verificam a chamada HTTP ao Ollama e a troca por config

**Conceitos novos:**

#### Troca de provedor sem mudar código (config-driven)
- O que é: usar um valor de configuração (nome do modelo) para decidir qual caminho de código executar.
- Que problema resolve: evita condicionar código à infraestrutura; basta mudar `.env` para trocar de provedor.
- Onde usei: `if "gemini" in modelo.lower()` em `_chamar_modelo` — mudar `MODELO_PADRAO=gemma3:1b` no `.env` já usa o Ollama.
- O que acontece quando dá errado: se o nome do modelo não seguir a convenção, pode chamar o provedor errado silenciosamente.
- Quando eu não usaria: quando os provedores têm interfaces muito diferentes que exigem lógica específica por provedor.
- Minha dúvida:

```
# .env
MODELO_PADRAO=gemma3:1b   # → usa Ollama automaticamente
# MODELO_PADRAO=gemini-3.6-flash  → usa Gemini
```

#### Por que `patch("httpx.post")` em vez de `patch("extrator.httpx")`
- O que é: o mock deve apontar para onde o objeto é **usado**, não onde foi definido.
- Que problema resolve: `httpx` é importado lazy dentro da função com `import httpx`; no momento do mock ele não existe como atributo do módulo extrator.
- Onde usei: `patch("httpx.post", ...)` intercepta a chamada no módulo `httpx` em `sys.modules`.
- O que acontece quando dá errado: se apontar para o lugar errado, o mock não é aplicado e o teste chama a função real.
- Quando eu não usaria: quando o módulo importa no nível do arquivo (`import httpx` no topo) — aí `patch("extrator.httpx.post")` funciona.
- Minha dúvida:

```python
# Correto quando httpx é importado lazily dentro da função:
with patch("httpx.post", return_value=mock):
    ...
```

---

**3 perguntas para você responder:**

1. Se você adicionar um novo provedor (ex: Anthropic), que mudança mínima seria necessária no `extrator.py`?
2. Por que o custo do Ollama é sempre `None` no resultado?
3. O que o Ollama retorna nos campos `prompt_eval_count` e `eval_count`?

### Tarefa 7 — Streaming

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/extrator.py` — `extrair_stream`, `_stream_gemini`, `_stream_ollama`
- `src/bancada_de_modelos/main.py` — rota `POST /respostas/stream` com `StreamingResponse`
- `tests/test_main.py` — 2 novos testes de streaming

**Conceitos novos:**

#### Generator (função com yield)
- O que é: função que produz valores um por vez em vez de retornar tudo de uma vez.
- Que problema resolve: permite enviar o texto ao cliente antes de o modelo terminar de gerar tudo.
- Onde usei: `extrair_stream` usa `yield from` para repassar os chunks conforme chegam.
- O que acontece quando dá errado: se a conexão cair durante o stream, o generator simplesmente para.
- Quando eu não usaria: quando o cliente precisa do conteúdo completo para fazer algo com ele (ex: validar JSON).
- Minha dúvida:

```python
def contar():
    yield 1  # pausa aqui, entrega 1
    yield 2  # pausa aqui, entrega 2
    yield 3  # pausa aqui, entrega 3


for n in contar():
    print(n)  # 1, depois 2, depois 3
```

#### StreamingResponse no FastAPI
- O que é: resposta HTTP que envia o corpo em partes ("chunked transfer"), sem esperar o conteúdo completo.
- Que problema resolve: o cliente começa a receber dados antes de o servidor terminar de processar.
- Onde usei: `StreamingResponse(extrair_stream(texto, modelo), media_type="text/plain")`.
- O que acontece quando dá errado: se o generator levantar exceção depois de o header já ter sido enviado, o cliente pode receber uma resposta truncada.
- Quando eu não usaria: quando o tamanho do conteúdo é pequeno e o cliente precisa do todo antes de agir.
- Minha dúvida:

```python
from fastapi.responses import StreamingResponse


@app.post("/stream")
def rota():
    def gerar():
        yield "parte 1"
        yield "parte 2"

    return StreamingResponse(gerar(), media_type="text/plain")
```

---

**3 perguntas para você responder:**

1. Por que `_stream_gemini` usa `for chunk in ...` em vez de um único `return`?
2. O que `yield from` faz de diferente do que simplesmente `for x in y: yield x`?
3. Por que a rota `/respostas/stream` é síncrona (`def`) enquanto `/comparacoes` é assíncrona (`async def`)?

### Tarefa 8 — Imagem

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/extrator.py` — `extrair_imagem`, `_chamar_gemini_imagem`, prompts de imagem
- `src/bancada_de_modelos/comparador.py` — `comparar_imagem`
- `src/bancada_de_modelos/main.py` — rota `POST /comparacoes/imagem` com `UploadFile`
- `tests/test_imagem.py` — 4 testes de extração por imagem

**Conceitos novos:**

#### Multimodalidade no Gemini
- O que é: a capacidade de enviar texto e imagem juntos em uma única chamada de API.
- Que problema resolve: permite extrair campos de uma nota em formato imagem sem OCR separado.
- Onde usei: `types.Part.from_bytes(data=imagem_bytes, mime_type=mime_type)` passado junto com o prompt.
- O que acontece quando dá errado: modelos sem suporte a visão (como Ollama gemma3:1b) retornam erro controlado.
- Quando eu não usaria: quando a imagem está em formato não suportado ou o custo de tokens de imagem é proibitivo.
- Minha dúvida:

```python
from google.genai import types

resposta = client.models.generate_content(
    model="gemini-3.6-flash",
    contents=[
        "Descreva esta imagem",
        types.Part.from_bytes(data=imagem_bytes, mime_type="image/jpeg"),
    ],
)
```

#### UploadFile no FastAPI
- O que é: tipo especial de parâmetro que representa um arquivo enviado via `multipart/form-data`.
- Que problema resolve: permite receber arquivos binários (imagens, PDFs) em rotas HTTP.
- Onde usei: `imagem: UploadFile` na rota `/comparacoes/imagem`; lemos com `await imagem.read()`.
- O que acontece quando dá errado: se o cliente não enviar `multipart/form-data`, a rota retorna 422.
- Quando eu não usaria: quando o cliente envia o arquivo como JSON base64 — aí um `str` comum basta.
- Minha dúvida:

```python
from fastapi import UploadFile


@app.post("/upload")
async def receber(arquivo: UploadFile):
    conteudo = await arquivo.read()  # bytes
    print(arquivo.filename, arquivo.content_type)
```

---

**3 perguntas para você responder:**

1. Por que `extrair_imagem` retorna um `ResultadoExtracao` com `tentativas=0` quando o modelo não suporta visão?
2. O que acontece se o cliente enviar uma imagem em PNG em vez de JPEG — o código funciona?
3. Por que a rota `/comparacoes/imagem` usa `Form(default=...)` em vez de um corpo JSON?

### Tarefa 9 — Conjunto de avaliação, tabela e README

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/avaliar.py` — script CLI `python -m bancada_de_modelos.avaliar`
- `data/notas_avaliacao.json` — 20 notas fictícias com resposta esperada
- `README.md` — documentação completa do projeto
- `tests/test_avaliar.py` — 3 testes do script de avaliação

**Conceitos novos:**

#### statistics.median e aggregate patterns
- O que é: `median` retorna o valor do meio de uma lista ordenada; aggregates são funções que reduzem uma lista a um único número.
- Que problema resolve: resumir o desempenho de um modelo em uma única métrica (ex: tempo mediano em vez de todos os tempos).
- Onde usei: `median(tempos)` para tempo de resposta; `sum(custos) / total * 100` para custo por 100 notas.
- O que acontece quando dá errado: `median([])` levanta `StatisticsError` — por isso uso `if tempos else None`.
- Quando eu não usaria: quando outliers importam (use `mean`) ou quando preciso da distribuição completa.
- Minha dúvida:

```python
from statistics import median

tempos = [1.5, 0.8, 2.1, 1.2, 0.9]
print(median(tempos))  # 1.2  (valor do meio após ordenar)
```

#### `__main__.py` vs `if __name__ == "__main__"`
- O que é: `if __name__ == "__main__"` executa código somente quando o arquivo é rodado diretamente; `python -m modulo` executa o bloco `__main__` do módulo.
- Que problema resolve: permite que o mesmo arquivo seja importado (para testes) e executado como script.
- Onde usei: `if __name__ == "__main__": main()` em `avaliar.py` permite `python -m bancada_de_modelos.avaliar`.
- O que acontece quando dá errado: se omitir, o código roda ao importar e quebra os testes.
- Quando eu não usaria: quando o módulo é só biblioteca e nunca é executado diretamente.
- Minha dúvida:

```python
# avaliar.py
def main():
    print("avaliando...")


if __name__ == "__main__":
    main()  # só roda com `python avaliar.py` ou `python -m bancada_de_modelos.avaliar`
```

---

**3 perguntas para você responder:**

1. Por que `data/` fica fora de `src/` em vez de dentro do pacote?
2. Se uma nota tiver `valor = Decimal("150")` e o esperado for `"150.00"`, o teste vai passar?
3. O que mudaria no script se você quisesse rodar as 20 notas em paralelo (simultâneas) em vez de sequencial?

## Tarefas concluídas

### Tarefa 1 — Formato da nota em Pydantic, com testes

**Arquivos criados:**
- `src/bancada_de_modelos/nota.py` — modelo `NotaFiscal` com 4 campos e 2 validadores
- `tests/test_nota.py` — 5 testes cobrindo o caminho feliz e os casos de erro

**Conceitos novos:**

#### Pydantic BaseModel
- O que é: uma classe que descreve a "forma" de um dado e valida os tipos automaticamente ao criar o objeto.
- Que problema resolve: evita verificar manualmente se cada campo tem o tipo certo; o Pydantic faz isso ao instanciar.
- Onde usei: `NotaFiscal(fornecedor=..., cnpj=..., data=..., valor=...)` já valida tudo.
- O que acontece quando dá errado: levanta `ValidationError` com uma lista de erros detalhados.
- Quando eu não usaria: para objetos internos simples onde a validação não agrega valor.
- Minha dúvida:

```python
from pydantic import BaseModel
from datetime import date


class NotaFiscal(BaseModel):
    fornecedor: str
    data: date


nota = NotaFiscal(fornecedor="Acme", data="2024-01-15")  # string → date automaticamente
```

#### field_validator
- O que é: um decorador que adiciona uma regra de validação extra a um campo específico.
- Que problema resolve: validações que vão além do tipo — por exemplo, "o valor não pode ser negativo".
- Onde usei: `valor_deve_ser_positivo` rejeita zero e negativos; `cnpj_formato_valido` verifica o padrão XX.XXX.XXX/XXXX-XX.
- O que acontece quando dá errado: `raise ValueError(...)` dentro do validador vira um item no `ValidationError`.
- Quando eu não usaria: quando a constraint cabe em `Field(gt=0)` — mais curto para casos simples.
- Minha dúvida:

```python
from pydantic import field_validator


class NotaFiscal(BaseModel):
    valor: Decimal

    @field_validator("valor")
    @classmethod
    def valor_positivo(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("deve ser positivo")
        return v  # sempre retorne o valor no fim
```

#### pytest.raises
- O que é: gerenciador de contexto que faz um teste passar quando o código levanta a exceção esperada.
- Que problema resolve: testar que erros são disparados corretamente (testar o caminho infeliz).
- Onde usei: `with pytest.raises(ValidationError):` em todos os testes de entrada inválida.
- O que acontece quando dá errado: se a exceção não for levantada, o teste falha.
- Quando eu não usaria: quando quero testar o retorno de uma chamada bem-sucedida.
- Minha dúvida:

```python
import pytest
from pydantic import ValidationError


def test_valor_negativo_e_invalido():
    with pytest.raises(ValidationError):
        NotaFiscal(fornecedor="X", cnpj="00.000.000/0001-00", data="2024-01-01", valor="-5")
```

---

**3 perguntas para você responder (sem consultar as respostas):**

1. Se você passar `valor="abc"` para `NotaFiscal`, o Pydantic levanta `ValidationError` ou `ValueError`? Por quê?
2. No `field_validator`, por que o método tem `@classmethod` além do próprio decorador?
3. Se eu remover o `return v` no final do validador, o que acontece com o campo após a validação?

### Tarefa 10 — Avaliação confiável

**Arquivos modificados:**
- `src/bancada_de_modelos/avaliar.py` — compara os campos pelo tipo, conta falhas de chamada e continua
- `tests/test_avaliar.py` — 2 testes novos

**Conceitos novos:**

#### Comparar valores, não textos
- O que é: converter os dois lados para o mesmo tipo antes de comparar.
- Que problema resolve: `150.0` e `150.00` são o mesmo dinheiro, mas textos diferentes.
- Onde usei: `NotaFiscal(**item["esperado"])` antes de comparar os campos.
- Minha dúvida:

```python
from decimal import Decimal

str(Decimal("150.0")) == str(Decimal("150.00"))  # False
Decimal("150.0") == Decimal("150.00")  # True
```

#### Falha de chamada e formato inválido
- O que é: falha é o modelo não responder; formato inválido é responder algo que não passa na validação.
- Que problema resolve: um limite de uso atingido não deve parecer erro de qualidade do modelo.
- Onde usei: contadores `falhas` e `invalidas` em `avaliar_modelo`.
- Minha dúvida:

---

**3 perguntas para você responder:**

1. Por que os testes antigos passavam mesmo com o erro na comparação de valores?
2. Por que o custo por 100 notas divide por `len(custos)` e não por `total`?
3. Quando capturar `Exception` é aceitável e quando esconde problemas?

### Tarefa 11 — Modelo atual, preços e modelo padrão

**Arquivos modificados:**
- `src/bancada_de_modelos/precos.json` — modelos e preços atuais, com fonte e data
- `src/bancada_de_modelos/config.py` — novo modelo padrão: `gemini-3.6-flash`
- `src/bancada_de_modelos/main.py` e `avaliar.py` — usam `settings.modelo_padrao`
- `tests/test_main.py` — teste que troca o padrão e confere as três rotas

**Conceitos novos:**

#### default_factory
- O que é: uma função que o Pydantic chama para criar o valor padrão a cada objeto.
- Que problema resolve: lê a configuração na hora da requisição, em vez de fixar o valor ao importar o arquivo.
- Onde usei: `RequisicaoComparacao` e `RequisicaoStream`.
- Minha dúvida:

```python
from pydantic import BaseModel, Field


class Pedido(BaseModel):
    modelo: str = Field(default_factory=lambda: settings.modelo_padrao)
```

---

**3 perguntas para você responder:**

1. Como uma configuração pode existir, ter documentação e mesmo assim não ter efeito?
2. O que acontece com o custo se você usar um modelo que não está em `precos.json`?
3. Por que guardar a data da consulta junto com os preços?

### Tarefa 12 — JSON no Ollama, tempo máximo e tokens de raciocínio

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/extrator.py` — `format: "json"` no Ollama, 60 segundos no Gemini, tokens de raciocínio na saída e JSON que não é objeto tratado como inválido
- `tests/test_gemini.py` — 3 testes; `tests/test_modelo_local.py` — confere formato e tempo

**Conceitos novos:**

#### Saída restrita a JSON
- O que é: o servidor só deixa o modelo gerar texto que forme JSON válido.
- Que problema resolve: modelos pequenos costumam colocar a resposta entre marcas de markdown, e o `json.loads` falha.
- Onde usei: `"format": "json"` no Ollama; no Gemini já havia `response_mime_type`.
- Quando não basta: o JSON pode ser válido e ter campos errados. A validação do Pydantic continua necessária.
- Minha dúvida:

```python
httpx.post(url, json={"model": "gemma3:1b", "prompt": prompt, "format": "json"})
```

#### Tokens de raciocínio
- O que é: tokens que o modelo gera "pensando" antes de responder. Não aparecem no texto, mas são cobrados como saída.
- Onde usei: `_contar_tokens_gemini`.
- Minha dúvida:

---

**3 perguntas para você responder:**

1. Por que pedir JSON no prompt não é garantia suficiente?
2. O que aconteceria com o custo estimado se os tokens de raciocínio fossem ignorados?
3. Por que o tempo máximo ficou em uma constante com a unidade no nome?

### Tarefa 13 — Tempo até o primeiro trecho

**Arquivos modificados:**
- `src/bancada_de_modelos/main.py` — cabeçalho `X-Tempo-Primeiro-Trecho` e erro 502
- `tests/test_main.py` — 2 testes novos

**Conceitos novos:**

#### next() e itertools.chain
- O que é: `next` pega um item do generator; `chain` junta esse item de volta com o restante.
- Que problema resolve: permite medir o primeiro trecho sem perdê-lo e sem esperar os outros.
- Onde usei: rota `/respostas/stream`.
- O que acontece quando dá errado: depois do primeiro trecho o status 200 já foi enviado, então uma falha no meio só corta a resposta.
- Minha dúvida:

```python
from itertools import chain

trechos = iter(["a", "b", "c"])
primeiro = next(trechos)
list(chain([primeiro], trechos))  # ["a", "b", "c"]
```

---

**3 perguntas para você responder:**

1. Por que o tempo cabe em um cabeçalho, mas o tempo total da resposta não caberia?
2. O que o cliente recebia antes, quando o modelo falhava logo no início?
3. Para quem usa, o que importa mais: o tempo até o primeiro trecho ou o tempo total?

### Tarefa 14 — CI, configuração de exemplo e README

**Arquivos criados/modificados:**
- `.github/workflows/ci.yml` — roda formatação, lint, tipos e testes a cada push
- `.vscode/` — atalhos para rodar a API e os testes
- `.env.example`, `pyproject.toml` e `README.md` — modelo padrão, descrição e exemplos atualizados

**Conceitos novos:**

#### Integração contínua (CI)
- O que é: um servidor que roda as verificações do projeto a cada envio.
- Que problema resolve: mostra se o projeto funciona em uma máquina limpa, não só na sua.
- Onde usei: GitHub Actions, com `uv sync --locked` para instalar as versões exatas do `uv.lock`.
- Minha dúvida:

```yaml
on: [push, pull_request]
jobs:
  qualidade:
    runs-on: ubuntu-latest
    steps:
      - run: uv run pytest
```

---

**3 perguntas para você responder:**

1. Qual é a diferença entre `ruff format .` e `ruff format --check .`?
2. Por que o CI consegue rodar os testes sem a chave do Gemini?
3. Por que os números de exemplo do README precisam dizer que são ilustrativos?

### Tarefa 16 — Uso gratuito

**Arquivos modificados:**
- `src/bancada_de_modelos/avaliar.py` — pausa entre as notas no Gemini e custo marcado como simulado
- `src/bancada_de_modelos/config.py` e `.env.example` — `PAUSA_GEMINI_SEGUNDOS`
- `tests/test_avaliar.py` — confere que só o Gemini tem pausa
- `README.md` — seção "Uso gratuito"

**Conceitos novos:**

#### Limite de requisições (rate limit)
- O que é: o máximo de chamadas que o serviço aceita por minuto ou por dia.
- Que problema resolve: a pausa espalha as chamadas para não receber o erro 429.
- Onde usei: `time.sleep` entre as notas, fora do trecho medido, para não alterar o tempo do modelo.
- Quando não basta: a pausa não ajuda se o limite diário acabar.
- Minha dúvida:

```python
import time

for nota in notas:
    extrair(nota, modelo)
    time.sleep(6)  # no máximo 10 notas por minuto
```

---

**3 perguntas para você responder:**

1. Por que a pausa fica fora da medição de tempo?
2. Por que uma nota pode gastar duas chamadas do limite?
3. Por que mostrar um custo simulado se o uso é gratuito?

### Tarefa 17 — Início com um comando

**Arquivos criados/modificados:**
- `start.py` — prepara o `.env`, mostra o que falta e roda a API, a avaliação e os testes
- `tests/test_start.py` — 4 testes
- `README.md` — reescrito para quem ainda não conhece o projeto

**Conceitos novos:**

#### argparse
- O que é: módulo do Python que lê os argumentos digitados no terminal.
- Que problema resolve: valida os comandos e gera a ajuda (`uv run start.py --help`).
- Onde usei: `main` em `start.py`.
- Minha dúvida:

```python
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--porta", default="8001")
print(parser.parse_args().porta)
```

#### subprocess.run
- O que é: roda outro programa e espera ele terminar.
- Onde usei: `rodar`, que chama FastAPI, ruff, mypy e pytest com o mesmo Python do projeto (`sys.executable`).
- Minha dúvida:

---

**3 perguntas para você responder:**

1. Por que `criar_env` nunca sobrescreve um `.env` existente?
2. Por que usar `sys.executable` em vez de escrever `python`?
3. O que o `uv run` faz antes de executar o `start.py` em um computador novo?

### Revisão antes da tarefa 15

A tarefa 15 continua pendente: ela depende da chave do Gemini e do Ollama. A avaliação foi conferida com servidores falsos, sem publicar números.

**Arquivos modificados:**
- `src/bancada_de_modelos/avaliar.py` — `--modelos "a, b,"` agora ignora espaços e itens vazios, que viravam nomes errados e colunas a mais
- `start.py` — as mensagens saem na ordem certa quando a saída vai para um arquivo
- `README.md` — custo do exemplo corrigido para `0.000562`, o valor que o código calcula
- `tests/test_avaliar.py` e `tests/test_start.py` — 3 testes novos

**Conceitos novos:**

#### Buffer de saída (flush)
- O que é: o Python acumula o texto do `print` e grava tudo de uma vez quando a saída não é um terminal.
- Que problema resolve: gravar em blocos é mais rápido, mas outro programa pode escrever antes.
- Onde usei: `sys.stdout.flush()` em `rodar`, antes do `subprocess.run`.
- Minha dúvida:

```python
import subprocess
import sys

print("primeiro")
sys.stdout.flush()  # sem isto, "primeiro" pode aparecer por último em um arquivo
subprocess.run([sys.executable, "-c", "print('segundo')"])
```

#### Arredondamento do Decimal
- O que é: no empate, o `quantize` arredonda para o dígito par mais próximo.
- Onde usei: em `calcular_custo`, `0.0005625` vira `0.000562`, e não `0.000563`.
- Minha dúvida:

---

**3 perguntas para você responder:**

1. Por que o problema da ordem não aparecia no terminal?
2. O que um espaço antes do nome do modelo causava na chamada ao Ollama?
3. Por que testar com um servidor HTTP falso encontra problemas que o `patch` não encontra?
