"""Avaliação de uma URL como texto, para o app da Parte 4.

A URL **nunca é acessada**: não há requisição, resolução de DNS nem download. Os atributos saem
de ``parse_url`` e ``lexical_features`` (Parte 1); o escore, do classificador lexical da Parte 4;
o grupo, do K-Means da Parte 3 reajustado. O resultado sempre vem com as ressalvas do modelo.
"""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.data.atributos import CATEGORICAL, LEXICAL, UNSUPERVISED, lexical_features, parse_url

RAIZ = Path(__file__).resolve().parents[2]
MODELO_LEXICAL = RAIZ / "models" / "classificador_lexical.joblib"
MODELO_KMEANS = RAIZ / "models" / "kmeans_lexical.joblib"

RESSALVAS_GERAIS = (
    "O modelo foi treinado na PhiUSIIL, em que 100% das URLs legítimas usam https e não têm "
    "caminho. Uma URL legítima com caminho longo ou sem https tende a receber escore alto.",
    "O escore mede semelhança com o phishing da base de treino; não é veredito. Use-o para "
    "priorizar a triagem, junto com outras evidências (reputação, cabeçalhos, conteúdo).",
    "O app só lê o texto da URL. Ele não acessa o endereço, não resolve DNS e não verifica a "
    "página.",
)


@lru_cache(maxsize=1)
def carregar_modelos(lexical: Path = MODELO_LEXICAL, kmeans: Path = MODELO_KMEANS) -> dict:
    """Lê os artefatos versionados em ``models/``."""
    return {"lexical": joblib.load(lexical), "kmeans": joblib.load(kmeans)}


def _linha(atributos: dict) -> pd.DataFrame:
    numericas = [name for name in LEXICAL if name not in CATEGORICAL]
    linha = pd.DataFrame([atributos], columns=list(LEXICAL))
    return linha.astype({name: "Int64" for name in numericas} | {"url_tld": "string"})


def ressalvas_especificas(atributos: dict) -> list[str]:
    """Alertas sobre os sinais que o artefato de coleta da PhiUSIIL tornou decisivos."""
    alertas = []
    if not atributos["url_scheme_is_https"]:
        alertas.append(
            "Sem https: na PhiUSIIL nenhuma legítima usa http, então este sinal pesa muito."
        )
    if atributos["url_path_chars"] > 1:
        alertas.append(
            "Tem caminho: na PhiUSIIL nenhuma legítima tem caminho, então URLs legítimas de "
            "páginas internas tendem a ser marcadas."
        )
    if atributos["url_scheme_is_https"] and atributos["url_path_chars"] <= 1:
        alertas.append(
            "https sem caminho é o formato de todas as legítimas da PhiUSIIL: um phishing nesse "
            "formato tende a escapar (ver reports/integracao/deteccao_por_estrutura.csv)."
        )
    return alertas


def avaliar_url(texto: str, modelos: dict | None = None) -> dict:
    """Atributos, escore, decisão no limiar, grupo do K-Means e ressalvas de uma URL."""
    modelos = modelos or carregar_modelos()
    try:
        url = parse_url(texto)
    except ValueError as erro:
        return {"valida": False, "erro": str(erro)}
    atributos = lexical_features(url)
    linha = _linha(atributos)

    lexical = modelos["lexical"]
    escore = float(lexical["modelo"].predict_proba(linha)[:, 1][0])
    variantes = {
        nome: {
            "escore": float(v["modelo"].predict_proba(linha)[:, 1][0]),
            "limiar": float(v["limiar"]),
        }
        for nome, v in lexical["variantes"].items()
    }
    kmeans = modelos["kmeans"]
    grupo = int(kmeans["modelo"].predict(linha[list(UNSUPERVISED)].astype(float))[0])
    return {
        "valida": True,
        "host": url.host,
        "atributos": atributos,
        "escore": escore,
        "limiar": float(lexical["limiar"]),
        "suspeita": escore >= lexical["limiar"],
        "variantes": variantes,
        "grupo": grupo,
        "grupo_urls_longas": grupo == kmeans["grupo_urls_longas"],
        "ressalvas": [*ressalvas_especificas(atributos), *RESSALVAS_GERAIS],
    }
