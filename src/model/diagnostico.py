"""Diagnóstico da Parte 4 sobre a Parte 2: poder de separação de cada atributo isolado.

Para cada coluna numérica de ``atributos.parquet`` (as que o modelo da Parte 2 usa), calcula no
teste reservado a ROC AUC do próprio valor como escore, orientada para phishing
(``max(AUC, 1 − AUC)``). Atributos com AUC perto de 1 sozinhos já separam as classes e indicam
sinais ligados ao processo de coleta da PhiUSIIL, não só ao comportamento do phishing.

Uso, na raiz do repositório::

    uv run python -m src.model.diagnostico
"""

from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score

from src.data.atributos import LEXICAL

DADOS = Path("data/processed/phiusiil")
SAIDA = Path("reports/integracao/auc_atributos_isolados.csv")
RECORD_ID = "record_id"


def auc_isolados(dados: Path = DADOS) -> pd.DataFrame:
    atributos = pd.read_parquet(dados / "atributos.parquet")
    rotulos = pd.read_parquet(dados / "rotulos.parquet")
    particoes = pd.read_parquet(dados / "particoes.parquet", columns=[RECORD_ID, "split"])
    juntos = atributos.merge(rotulos, on=RECORD_ID).merge(particoes, on=RECORD_ID)
    teste = juntos[juntos["split"].eq("test")]
    phishing = teste["label"].eq(0).astype(int)
    linhas = []
    for nome in teste.drop(columns=[RECORD_ID, "label", "split"]).select_dtypes("number"):
        valores = teste[nome].astype(float)
        if valores.isna().any() or valores.nunique() < 2:
            continue
        auc = roc_auc_score(phishing, valores)
        linhas.append(
            {
                "atributo": nome,
                "auc_orientada": max(auc, 1 - auc),
                "maior_indica_phishing": auc >= 0.5,
                "lexical_da_parte4": nome in LEXICAL,
            }
        )
    tabela = pd.DataFrame(linhas).sort_values("auc_orientada", ascending=False)
    return tabela.reset_index(drop=True)


def main() -> None:
    tabela = auc_isolados()
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(SAIDA, index=False)
    print(tabela.head(12).round(4).to_string(index=False))
    print(f"{int(tabela['auc_orientada'].ge(0.95).sum())} de {len(tabela)} com AUC >= 0,95")


if __name__ == "__main__":
    main()
