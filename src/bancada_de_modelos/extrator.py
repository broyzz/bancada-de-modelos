"""Extração de campos de notas fiscais via LLM."""

import json

from bancada_de_modelos.config import settings
from bancada_de_modelos.nota import NotaFiscal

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


def extrair(texto: str, modelo: str) -> NotaFiscal:
    """Envia o texto a um modelo e devolve a nota validada."""
    prompt = PROMPT_EXTRACAO.format(texto=texto)
    resposta = _chamar_modelo(prompt, modelo)
    return _parsear_nota(resposta)


def _parsear_nota(resposta: str) -> NotaFiscal:
    dados = json.loads(resposta)
    return NotaFiscal(**dados)


def _chamar_modelo(prompt: str, modelo: str) -> str:
    if "gemini" in modelo.lower():
        return _chamar_gemini(prompt, modelo)
    return _chamar_ollama(prompt, modelo)


def _chamar_gemini(prompt: str, modelo: str) -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    resposta = client.models.generate_content(
        model=modelo,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    if resposta.text is None:
        raise ValueError("Modelo não retornou texto")
    return resposta.text


def _chamar_ollama(prompt: str, modelo: str) -> str:
    import httpx

    r = httpx.post(
        f"{settings.ollama_url}/api/generate",
        json={"model": modelo, "prompt": prompt, "stream": False},
        timeout=60.0,
    )
    r.raise_for_status()
    return r.json()["response"]
