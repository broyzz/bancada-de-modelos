import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import httpx

from start import chave_configurada, criar_env, modelos_do_ollama


def test_cria_env_a_partir_do_exemplo(tmp_path: Path) -> None:
    (tmp_path / ".env.example").write_text("A=1", encoding="utf-8")
    assert criar_env(tmp_path) is True
    assert (tmp_path / ".env").read_text(encoding="utf-8") == "A=1"


def test_nao_altera_env_existente(tmp_path: Path) -> None:
    (tmp_path / ".env.example").write_text("A=1", encoding="utf-8")
    (tmp_path / ".env").write_text("A=meu valor", encoding="utf-8")
    assert criar_env(tmp_path) is False
    assert (tmp_path / ".env").read_text(encoding="utf-8") == "A=meu valor"


def test_chave_de_exemplo_nao_conta_como_configurada() -> None:
    assert not chave_configurada("")
    assert not chave_configurada("sua_chave_aqui")
    assert chave_configurada("uma-chave-qualquer")


def test_ollama_desligado_devolve_none() -> None:
    with patch("httpx.get", side_effect=httpx.ConnectError("desligado")):
        assert modelos_do_ollama("http://localhost:11434") is None


def test_mensagens_saem_antes_do_comando_iniciado() -> None:
    """Vale também quando a saída vai para um arquivo, em que o Python acumula os textos."""
    codigo = "from start import rodar; print('antes'); rodar('platform')"
    saida = subprocess.run(
        [sys.executable, "-c", codigo],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parents[1],
    ).stdout
    assert saida.startswith("antes")
