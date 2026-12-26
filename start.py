"""Ponto de partida do projeto: prepara o ambiente e roda os comandos.

uv run start.py            prepara o .env, mostra o que falta e inicia a API
uv run start.py verificar  só mostra o que está configurado
uv run start.py avaliar    roda as 20 notas e mostra a tabela comparativa
uv run start.py testar     roda formatação, lint, tipos e testes
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CHAVE_DE_EXEMPLO = "sua_chave_aqui"


def criar_env(raiz: Path) -> bool:
    """Cria o .env a partir do exemplo. Nunca altera um .env que já existe."""
    destino = raiz / ".env"
    if destino.exists():
        return False
    shutil.copyfile(raiz / ".env.example", destino)
    return True


def chave_configurada(chave: str) -> bool:
    return chave.strip() not in ("", CHAVE_DE_EXEMPLO)


def modelos_do_ollama(url: str) -> list[str] | None:
    """Lista os modelos instalados, ou None se o Ollama não responder."""
    import httpx

    try:
        resposta = httpx.get(f"{url}/api/tags", timeout=3)
        resposta.raise_for_status()
        return [m["name"] for m in resposta.json()["models"]]
    except (httpx.HTTPError, ValueError, KeyError):
        return None


def verificar() -> None:
    """Mostra quais modelos estão prontos para uso."""
    from bancada_de_modelos.config import settings

    print("\nSituação dos modelos:")
    if chave_configurada(settings.gemini_api_key):
        print("  [ok]    Gemini: chave encontrada (não testada)")
    else:
        print("  [falta] Gemini: crie uma chave em https://aistudio.google.com/apikey")
        print("          e coloque em GEMINI_API_KEY no arquivo .env")

    instalados = modelos_do_ollama(settings.ollama_url)
    if instalados is None:
        print(f"  [falta] Ollama: sem resposta em {settings.ollama_url}")
        print("          instale em https://ollama.com e rode: ollama pull gemma3:1b")
    elif not instalados:
        print("  [falta] Ollama: nenhum modelo instalado. Rode: ollama pull gemma3:1b")
    else:
        print(f"  [ok]    Ollama: {', '.join(instalados)}")
    print(f"  Modelo padrão: {settings.modelo_padrao}\n")


def rodar(*argumentos: str) -> int:
    """Roda um módulo Python do ambiente do projeto e devolve o código de saída."""
    sys.stdout.flush()  # mostra as mensagens anteriores antes das do comando
    return subprocess.run([sys.executable, "-m", *argumentos]).returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "comando",
        nargs="?",
        default="servidor",
        choices=["servidor", "verificar", "avaliar", "testar"],
    )
    parser.add_argument("--porta", default="8001", help="porta da API (padrão: 8001)")
    parser.add_argument("--modelos", help="modelos da avaliação, separados por vírgula")
    args = parser.parse_args()

    os.chdir(RAIZ)  # o .env e os comandos dependem da pasta do projeto

    if args.comando == "testar":
        codigos = [
            rodar("ruff", "format", "--check", "."),
            rodar("ruff", "check", "."),
            rodar("mypy"),
            rodar("pytest", "-q"),
        ]
        return max(codigos)

    if criar_env(RAIZ):
        print("Arquivo .env criado a partir do .env.example.")
    verificar()

    if args.comando == "verificar":
        return 0
    if args.comando == "avaliar":
        return rodar("bancada_de_modelos.avaliar", *([args.modelos] if args.modelos else []))

    print(f"Abra http://localhost:{args.porta}/docs para testar. Ctrl+C encerra.\n", flush=True)
    return rodar("fastapi", "dev", "src/bancada_de_modelos/main.py", "--port", args.porta)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
