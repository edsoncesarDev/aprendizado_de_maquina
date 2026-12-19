"""App e inferência da Parte 4 com os modelos versionados; nenhuma URL é acessada."""

import socket

import pytest
from streamlit.testing.v1 import AppTest

from src.deployment.inferencia import RAIZ, avaliar_url


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    def bloqueado(*_, **__):
        raise AssertionError("a avaliação de URL não pode acessar a rede")

    monkeypatch.setattr(socket, "getaddrinfo", bloqueado)
    monkeypatch.setattr(socket.socket, "connect", bloqueado)


def test_url_invalida_nao_quebra():
    resultado = avaliar_url("isto não é uma url")
    assert resultado["valida"] is False and resultado["erro"]


def test_resultado_tem_escore_limiar_grupo_e_ressalvas():
    resultado = avaliar_url("http://192.0.2.10/conta/entrar.php?id=1&sessao=2&x=%41")
    assert resultado["valida"] is True
    assert 0 <= resultado["escore"] <= 1
    assert resultado["suspeita"] is True
    assert resultado["atributos"]["url_host_is_ip"] == 1
    assert set(resultado["variantes"]) == {"lexical_contrato", "sem_https_e_caminho", "so_host"}
    assert resultado["grupo"] in {0, 1}
    assert any("Sem https" in texto for texto in resultado["ressalvas"])


def test_formato_das_legitimas_da_base_recebe_escore_baixo_e_alerta():
    resultado = avaliar_url("https://www.exemplo.com.br")
    assert resultado["escore"] < resultado["limiar"]
    assert any("https sem caminho" in texto for texto in resultado["ressalvas"])


def test_app_streamlit_carrega_e_avalia_sem_excecao():
    app = AppTest.from_file(str(RAIZ / "src" / "deployment" / "app.py"), default_timeout=60)
    app.run()
    assert not app.exception
    app.text_input[0].input("https://login.exemplo.test/conta").run()
    assert not app.exception
    assert app.metric[0].label == "Escore de phishing"
