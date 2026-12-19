"""Monitoramento de desvio de distribuição pelo PSI (Parte 4).

Adaptado de ``src/deployment/monitoramento.py`` do repositório
``aislansf/devsecops-aprendizado-maquina`` (Aislan Freitas), que calcula o PSI
(*Population Stability Index*) com faixas pelos quantis da referência. As mudanças aqui:
nomes em pt-BR mantidos, uma função que monta a tabela de PSI por janela, o tratamento de
valores ausentes e um corte fixo em 0,5 somado aos quantis. Sem esse corte, atributos binários
ou de contagem com muitos zeros (``url_scheme_is_https``, ``url_query_chars``) caem numa faixa
única e o PSI sai 0 por construção, mesmo com a distribuição mudando.

Faixas de leitura usuais do PSI:

- abaixo de 0,10: estável;
- de 0,10 a 0,25: atenção, a distribuição começou a mudar;
- acima de 0,25: mudança forte; o modelo pode estar vendo dados diferentes dos do treino.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MINIMO = 1e-4  # proporção mínima de cada faixa, para o log não explodir com faixas vazias


def _psi(proporcao_referencia: np.ndarray, proporcao_atual: np.ndarray) -> float:
    r = np.clip(proporcao_referencia, MINIMO, None)
    a = np.clip(proporcao_atual, MINIMO, None)
    return float(np.sum((a - r) * np.log(a / r)))


def indice_estabilidade(referencia, atual, n_faixas: int = 10) -> float:
    """PSI de uma variável numérica, com faixas pelos quantis da referência (o treino).

    Variáveis com muitos valores repetidos (contagens com muito zero) ficam com menos faixas:
    os quantis iguais se fundem. Valores ausentes são descartados dos dois lados.
    """
    referencia = pd.Series(referencia, dtype="Float64").dropna().to_numpy(dtype=float)
    atual = pd.Series(atual, dtype="Float64").dropna().to_numpy(dtype=float)
    if len(referencia) == 0 or len(atual) == 0:
        return float("nan")
    quantis = np.unique(np.quantile(referencia, np.linspace(0, 1, n_faixas + 1)))
    # Mínimo e máximo da referência viram infinitos; 0,5 separa zero de positivo nas contagens.
    internos = np.unique(np.append(quantis[1:-1], 0.5))
    cortes = np.concatenate([[-np.inf], internos, [np.inf]])
    r = np.histogram(referencia, cortes)[0] / len(referencia)
    a = np.histogram(atual, cortes)[0] / len(atual)
    return _psi(r, a)


def indice_estabilidade_categorias(referencia, atual) -> float:
    """PSI de uma variável categórica: cada categoria (inclusive ausente) é uma faixa."""
    r = pd.Series(referencia).astype(str).value_counts(normalize=True)
    a = pd.Series(atual).astype(str).value_counts(normalize=True)
    categorias = r.index.union(a.index)
    return _psi(
        r.reindex(categorias, fill_value=0).to_numpy(),
        a.reindex(categorias, fill_value=0).to_numpy(),
    )


def situacao_psi(valor: float) -> str:
    """Leitura do PSI pelas faixas usuais."""
    if np.isnan(valor):
        return "sem dados"
    if valor < 0.10:
        return "estável"
    if valor < 0.25:
        return "atenção"
    return "mudança"


def psi_por_janela(
    referencia: pd.DataFrame,
    atual: pd.DataFrame,
    janela: str,
    numericas: list[str],
    categoricas: list[str] = (),
) -> pd.DataFrame:
    """Tabela longa com o PSI de cada atributo em cada janela de ``atual``."""
    linhas = []
    for rotulo, grupo in atual.groupby(janela, observed=True, sort=True):
        for nome in numericas:
            valor = indice_estabilidade(referencia[nome], grupo[nome])
            linhas.append({janela: rotulo, "atributo": nome, "psi": valor, "registros": len(grupo)})
        for nome in categoricas:
            valor = indice_estabilidade_categorias(referencia[nome], grupo[nome])
            linhas.append({janela: rotulo, "atributo": nome, "psi": valor, "registros": len(grupo)})
    tabela = pd.DataFrame(linhas)
    if not tabela.empty:
        tabela["situacao"] = tabela["psi"].map(situacao_psi)
    return tabela
