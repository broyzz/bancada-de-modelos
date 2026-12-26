"""Extração de campos de notas fiscais via LLM."""

import json
import time

from pydantic import BaseModel, ValidationError

from bancada_de_modelos.config import settings
from bancada_de_modelos.medicao import Medicao, calcular_custo
from bancada_de_modelos.nota import NotaFiscal

TEMPO_MAXIMO_SEGUNDOS = 60

PROMPT_EXTRACAO = """\
Extraia os campos abaixo do texto de uma nota fiscal.
Devolva SOMENTE JSON válido, sem comentários ou markdown, com exatamente estas chaves:
  "fornecedor": nome do fornecedor (string)
  "cnpj": CNPJ no formato XX.XXX.XXX/XXXX-XX (string)
  "data": data da nota no formato YYYY-MM-DD (string)
  "valor": valor total positivo em decimal (número)

Texto:
{texto}
"""

PROMPT_REEXTRACAO = """\
A extração anterior retornou dados inválidos. Erro:
{erro}

Revise e devolva SOMENTE JSON válido com os mesmos campos.

Texto:
{texto}
"""

PROMPT_EXTRACAO_IMAGEM = """\
Extraia os campos abaixo da nota fiscal na imagem.
Devolva SOMENTE JSON válido, sem comentários ou markdown, com exatamente estas chaves:
  "fornecedor": nome do fornecedor (string)
  "cnpj": CNPJ no formato XX.XXX.XXX/XXXX-XX (string)
  "data": data da nota no formato YYYY-MM-DD (string)
  "valor": valor total positivo em decimal (número)
"""

PROMPT_REEXTRACAO_IMAGEM = """\
A extração anterior retornou dados inválidos. Erro:
{erro}

Revise a imagem e devolva SOMENTE JSON válido com os mesmos campos.
"""


class ResultadoExtracao(BaseModel):
    modelo: str
    nota: NotaFiscal | None = None
    tentativas: int = 1
    erro: str | None = None
    medicao: Medicao | None = None


def extrair(texto: str, modelo: str) -> ResultadoExtracao:
    """Envia o texto a um modelo, valida e tenta novamente se inválido."""
    inicio = time.perf_counter()
    prompt = PROMPT_EXTRACAO.format(texto=texto)
    resposta, tokens_in, tokens_out = _chamar_modelo(prompt, modelo)

    tentativas = 1
    nota = None
    erro = None

    try:
        nota = _parsear_nota(resposta)
    except (ValidationError, ValueError, json.JSONDecodeError) as exc:
        tentativas = 2
        prompt2 = PROMPT_REEXTRACAO.format(erro=str(exc), texto=texto)
        resposta2, tokens_in2, tokens_out2 = _chamar_modelo(prompt2, modelo)
        tokens_in = _somar(tokens_in, tokens_in2)
        tokens_out = _somar(tokens_out, tokens_out2)
        try:
            nota = _parsear_nota(resposta2)
        except (ValidationError, ValueError, json.JSONDecodeError) as exc2:
            erro = str(exc2)

    medicao = Medicao(
        tempo_segundos=round(time.perf_counter() - inicio, 3),
        tokens_entrada=tokens_in,
        tokens_saida=tokens_out,
        custo=calcular_custo(modelo, tokens_in, tokens_out),
    )
    return ResultadoExtracao(
        modelo=modelo, nota=nota, tentativas=tentativas, erro=erro, medicao=medicao
    )


def _parsear_nota(resposta: str) -> NotaFiscal:
    return NotaFiscal.model_validate(json.loads(resposta))


def _somar(a: int | None, b: int | None) -> int | None:
    if a is None and b is None:
        return None
    return (a or 0) + (b or 0)


def _chamar_modelo(prompt: str, modelo: str) -> tuple[str, int | None, int | None]:
    if "gemini" in modelo.lower():
        return _chamar_gemini(prompt, modelo)
    return _chamar_ollama(prompt, modelo)


def _criar_cliente_gemini():
    from google import genai
    from google.genai import types

    return genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=TEMPO_MAXIMO_SEGUNDOS * 1000),  # milissegundos
    )


def _contar_tokens_gemini(uso) -> tuple[int | None, int | None]:
    """Soma os tokens de raciocínio à saída, porque o Gemini cobra os dois juntos."""
    if uso is None:
        return None, None
    return uso.prompt_token_count, _somar(uso.candidates_token_count, uso.thoughts_token_count)


def _chamar_gemini(prompt: str, modelo: str) -> tuple[str, int | None, int | None]:
    from google.genai import types

    client = _criar_cliente_gemini()
    resposta = client.models.generate_content(
        model=modelo,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    if resposta.text is None:
        raise ValueError("Modelo não retornou texto")
    return resposta.text, *_contar_tokens_gemini(resposta.usage_metadata)


def extrair_imagem(
    imagem_bytes: bytes, modelo: str, mime_type: str = "image/jpeg"
) -> ResultadoExtracao:
    """Extrai os campos de uma nota fiscal em imagem (requer modelo com suporte a visão)."""
    if "gemini" not in modelo.lower():
        return ResultadoExtracao(
            modelo=modelo,
            erro=f"Modelo {modelo} não suporta análise de imagem",
            tentativas=0,
        )

    inicio = time.perf_counter()
    resposta, tokens_in, tokens_out = _chamar_gemini_imagem(
        PROMPT_EXTRACAO_IMAGEM, modelo, imagem_bytes, mime_type
    )

    tentativas = 1
    nota = None
    erro = None

    try:
        nota = _parsear_nota(resposta)
    except (ValidationError, ValueError, json.JSONDecodeError) as exc:
        tentativas = 2
        resposta2, tokens_in2, tokens_out2 = _chamar_gemini_imagem(
            PROMPT_REEXTRACAO_IMAGEM.format(erro=str(exc)), modelo, imagem_bytes, mime_type
        )
        tokens_in = _somar(tokens_in, tokens_in2)
        tokens_out = _somar(tokens_out, tokens_out2)
        try:
            nota = _parsear_nota(resposta2)
        except (ValidationError, ValueError, json.JSONDecodeError) as exc2:
            erro = str(exc2)

    medicao = Medicao(
        tempo_segundos=round(time.perf_counter() - inicio, 3),
        tokens_entrada=tokens_in,
        tokens_saida=tokens_out,
        custo=calcular_custo(modelo, tokens_in, tokens_out),
    )
    return ResultadoExtracao(
        modelo=modelo, nota=nota, tentativas=tentativas, erro=erro, medicao=medicao
    )


def _chamar_gemini_imagem(
    prompt: str, modelo: str, imagem_bytes: bytes, mime_type: str
) -> tuple[str, int | None, int | None]:
    from google.genai import types

    client = _criar_cliente_gemini()
    resposta = client.models.generate_content(
        model=modelo,
        contents=[prompt, types.Part.from_bytes(data=imagem_bytes, mime_type=mime_type)],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    if resposta.text is None:
        raise ValueError("Modelo não retornou texto")
    return resposta.text, *_contar_tokens_gemini(resposta.usage_metadata)


def extrair_stream(texto: str, modelo: str):
    """Gera os trechos de texto do modelo à medida que chegam (generator)."""
    prompt = PROMPT_EXTRACAO.format(texto=texto)
    if "gemini" in modelo.lower():
        yield from _stream_gemini(prompt, modelo)
    else:
        yield from _stream_ollama(prompt, modelo)


def _stream_gemini(prompt: str, modelo: str):
    client = _criar_cliente_gemini()
    for chunk in client.models.generate_content_stream(model=modelo, contents=prompt):
        if chunk.text:
            yield chunk.text


def _stream_ollama(prompt: str, modelo: str):
    import httpx

    with httpx.stream(
        "POST",
        f"{settings.ollama_url}/api/generate",
        json={"model": modelo, "prompt": prompt, "stream": True, "format": "json"},
        timeout=TEMPO_MAXIMO_SEGUNDOS,
    ) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                dados = json.loads(line)
                if dados.get("response"):
                    yield dados["response"]


def _chamar_ollama(prompt: str, modelo: str) -> tuple[str, int | None, int | None]:
    import httpx

    r = httpx.post(
        f"{settings.ollama_url}/api/generate",
        json={"model": modelo, "prompt": prompt, "stream": False, "format": "json"},
        timeout=TEMPO_MAXIMO_SEGUNDOS,
    )
    r.raise_for_status()
    dados = r.json()
    return (
        dados["response"],
        dados.get("prompt_eval_count"),
        dados.get("eval_count"),
    )
