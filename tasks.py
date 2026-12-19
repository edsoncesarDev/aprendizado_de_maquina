"""Tarefas do projeto executadas com o invoke.

Liste as tarefas disponíveis com `uv run invoke --list`.
"""

import os
from pathlib import Path
from shlex import quote as _posix_quote
from subprocess import list2cmdline
from tempfile import TemporaryDirectory

from invoke import task

NOTEBOOKS = (
    Path("notebooks/01-obj1-caracteristicas-phishing.ipynb"),
    Path("notebooks/02-obj3-marcas-tempo.ipynb"),
)


def quote(valor: str) -> str:
    """Aspas do shell em uso: o invoke roda o cmd.exe no Windows e o sh nos demais."""
    return list2cmdline([valor]) if os.name == "nt" else _posix_quote(valor)


@task
def lab(c):
    """Abre o JupyterLab."""
    c.run("jupyter lab")


@task
def app(c):
    """Executa a aplicação Streamlit definida em src/deployment/app.py."""
    c.run("streamlit run src/deployment/app.py")


@task
def docs(c):
    """Serve a documentação localmente em http://127.0.0.1:8000."""
    c.run("mkdocs serve")


@task
def build(c):
    """Gera o site estático da documentação no diretório site/."""
    c.run("mkdocs build")


@task(help={"arquivo": "ZIP oficial da UCI 967 já baixado (opcional)."})
def ingestao(c, arquivo=None):
    """Obtém e verifica o snapshot original da PhiUSIIL."""
    comando = "python -m src.data.ingestao"
    if arquivo is not None:
        comando += f" --arquivo {quote(arquivo)}"
    c.run(comando)


@task
def preparacao(c):
    """Valida a PhiUSIIL e gera dados tratados e partições por domínio."""
    c.run("python -m src.data.preparacao")


@task(
    help={
        "arquivo": "online-valid.csv (ou .csv.bz2) oficial já baixado (opcional).",
        "novo": "Coleta outro snapshot mesmo havendo um anterior (uma requisição).",
    }
)
def phishtank(c, arquivo=None, novo=False):
    """Coleta (uma requisição) ou valida o snapshot do PhishTank e grava a qualidade."""
    comando = "python -m src.data.phishtank"
    if arquivo is not None:
        comando += f" --arquivo {quote(arquivo)}"
    if novo:
        comando += " --novo"
    c.run(comando)


@task
def lexical(c):
    """Treina e avalia o classificador lexical da Parte 4 (CV agrupada e teste)."""
    c.run("python -m src.model.lexical")


@task
def temporal(c):
    """Gera ranking de marcas, sazonalidade e tempo até verificação (Objetivo 3)."""
    c.run("python -m src.model.temporal")


@task
def integracao(c):
    """Aplica classificador lexical, K-Means e PSI às janelas do PhishTank."""
    c.run("python -m src.model.integracao")


@task(pre=[phishtank, lexical, temporal, integracao])
def parte4(c):
    """Executa a Parte 4 de ponta a ponta sobre o snapshot local."""


@task
def notebooks(c):
    """Executa os notebooks e regenera tabelas e figuras."""
    with TemporaryDirectory(prefix="phiusiil-notebooks-") as destino:
        for notebook in NOTEBOOKS:
            c.run(
                "jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=600 "
                f"--output-dir={quote(destino)} {quote(str(notebook))}"
            )


@task
def lint(c):
    """Verifica o código com o ruff (lint e formatação)."""
    c.run("ruff check src tasks.py")
    c.run("ruff format --check src tasks.py")


@task
def fmt(c):
    """Formata o código e aplica correções automáticas do ruff."""
    c.run("ruff format src tasks.py")
    c.run("ruff check --fix src tasks.py")


@task
def test(c):
    """Executa a suíte de testes com o pytest."""
    c.run("pytest")
