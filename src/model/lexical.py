"""Classificador lexical da Parte 4: só atributos calculáveis a partir do texto da URL.

O modelo da Parte 2 usa 62 colunas, várias obtidas ao abrir a página, e por isso não se aplica
a uma URL nova. Este classificador usa o perfil ``sem_similaridade`` do contrato da Parte 1
(``build_preprocessor``), com:

* validação cruzada no treino agrupada por ``domain_group`` (nenhum domínio em duas dobras);
* limiar escolhido nas previsões fora da dobra: a maior revocação com taxa de falsos positivos
  de no máximo 1% (10 falsos positivos por 1.000 URLs legítimas);
* uma única avaliação no teste reservado, com as métricas do Objetivo 1.

Duas variantes de diagnóstico medem quanto do resultado vem do artefato de coleta da PhiUSIIL
(legítimas sempre com ``https`` e sem caminho): sem ``https`` e sem tamanho de caminho, e só
atributos do host. Uma terceira, com o perfil ``com_similaridade``, repete o mesmo protocolo
com ``URLSimilarityIndex`` para a comparação com/sem exigida pelo Objetivo 1; ela fica só no
relatório, porque o índice não pode ser calculado para uma URL nova.

Uso, na raiz do repositório::

    uv run invoke lexical
"""

import argparse
import json
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline, make_pipeline

from src.data.atributos import LEXICAL, SIMILARITY, SUPERVISED, build_preprocessor

DADOS = Path("data/processed/phiusiil")
SAIDA = Path("reports/integracao")
MODELO = Path("models/classificador_lexical.joblib")
SEED = 42
PERFIL = "sem_similaridade"
N_DOBRAS = 5
MAX_FPR = 0.01
RECORD_ID = "record_id"
TARGET = "label"
# nome: (perfil do contrato, colunas removidas, exportada para o app)
VARIANTES = {
    "lexical_contrato": (PERFIL, (), True),
    "sem_https_e_caminho": (PERFIL, ("url_scheme_is_https", "url_path_chars"), True),
    "so_host": (
        PERFIL,
        tuple(
            name for name in LEXICAL if name not in {"url_host_chars", "url_host_is_ip", "url_tld"}
        ),
        True,
    ),
    "com_similaridade": ("com_similaridade", (), False),
}


def carregar(dados: Path = DADOS) -> pd.DataFrame:
    """Junta atributos lexicais, rótulo e partição pelo ``record_id`` (não por posição)."""
    colunas = [RECORD_ID, *LEXICAL, SIMILARITY]
    atributos = pd.read_parquet(dados / "atributos.parquet", columns=colunas)
    rotulos = pd.read_parquet(dados / "rotulos.parquet")
    particoes = pd.read_parquet(dados / "particoes.parquet")
    juntos = atributos.merge(rotulos, on=RECORD_ID, validate="one_to_one").merge(
        particoes, on=RECORD_ID, validate="one_to_one"
    )
    # Phishing é o evento positivo; no rótulo original ele tem código 0.
    juntos["phishing"] = juntos[TARGET].eq(0).astype(int)
    return juntos


def criar_modelo(remover: tuple[str, ...] = (), perfil: str = PERFIL) -> Pipeline:
    """Pré-processamento do contrato (sem as colunas removidas) e regressão logística."""
    preprocessador = build_preprocessor(perfil)
    preprocessador.transformers = [
        (nome, etapa, [coluna for coluna in colunas if coluna not in remover])
        for nome, etapa, colunas in preprocessador.transformers
    ]
    preprocessador.transformers = [t for t in preprocessador.transformers if t[2]]
    return make_pipeline(preprocessador, LogisticRegression(max_iter=2000))


def escolher_limiar(y: np.ndarray, escore: np.ndarray, max_fpr: float = MAX_FPR) -> float:
    """Maior revocação com taxa de falsos positivos até ``max_fpr``."""
    fpr, tpr, limiares = roc_curve(y, escore)
    validos = np.flatnonzero(fpr <= max_fpr)
    melhor = validos[np.argmax(tpr[validos])]
    return float(min(limiares[melhor], 1.0))


def ponto_operacao(y: np.ndarray, escore: np.ndarray, limiar: float) -> dict:
    """Métricas do Objetivo 1 para um limiar fixo (phishing = 1)."""
    previsto = (escore >= limiar).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, previsto, labels=[0, 1]).ravel()
    legitimas = tn + fp
    return {
        "limiar": float(limiar),
        "precisao": float(tp / (tp + fp)) if tp + fp else 0.0,
        "revocacao": float(tp / (tp + fn)) if tp + fn else 0.0,
        "taxa_falsos_positivos": float(fp / legitimas) if legitimas else 0.0,
        "fp_por_1000_legitimas": float(1000 * fp / legitimas) if legitimas else 0.0,
        "matriz_confusao": {"vn": int(tn), "fp": int(fp), "fn": int(fn), "vp": int(tp)},
    }


def validar(
    treino: pd.DataFrame, remover: tuple[str, ...] = (), perfil: str = PERFIL
) -> tuple[pd.DataFrame, np.ndarray]:
    """Validação cruzada agrupada por domínio; devolve métricas por dobra e escores OOF."""
    y = treino["phishing"].to_numpy()
    dobras = StratifiedGroupKFold(n_splits=N_DOBRAS, shuffle=True, random_state=SEED)
    escores = np.zeros(len(treino))
    linhas = []
    for numero, (ajuste, valida) in enumerate(dobras.split(treino, y, treino["domain_group"])):
        modelo = criar_modelo(remover, perfil).fit(treino.iloc[ajuste], y[ajuste])
        escores[valida] = modelo.predict_proba(treino.iloc[valida])[:, 1]
        linhas.append(
            {
                "dobra": numero,
                "registros": len(valida),
                "prevalencia": float(y[valida].mean()),
                "ap": float(average_precision_score(y[valida], escores[valida])),
                "roc_auc": float(roc_auc_score(y[valida], escores[valida])),
            }
        )
    return pd.DataFrame(linhas), escores


def executar(dados: Path = DADOS, saida: Path = SAIDA, destino_modelo: Path = MODELO) -> dict:
    juntos = carregar(dados)
    treino = juntos[juntos["split"].eq("train")].reset_index(drop=True)
    teste = juntos[juntos["split"].eq("test")].reset_index(drop=True)
    y_treino = treino["phishing"].to_numpy()
    y_teste = teste["phishing"].to_numpy()
    saida.mkdir(parents=True, exist_ok=True)

    resumo = {
        "perfil": PERFIL,
        "atributos": list(LEXICAL),
        "semente": SEED,
        "dobras": N_DOBRAS,
        "regra_limiar": f"maior revocação com taxa de falsos positivos <= {MAX_FPR} na validação",
        "treino": {"registros": len(treino), "phishing": int(y_treino.sum())},
        "teste": {
            "registros": len(teste),
            "phishing": int(y_teste.sum()),
            "prevalencia": float(y_teste.mean()),
        },
        "variantes": {},
        "gerado_em_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "scikit-learn": version("scikit-learn"),
    }
    tabelas_cv = []
    artefato = {"variantes": {}}
    for nome, (perfil, remover, exportar) in VARIANTES.items():
        cv, oof = validar(treino, remover, perfil)
        cv.insert(0, "variante", nome)
        tabelas_cv.append(cv)
        limiar = escolher_limiar(y_treino, oof)
        modelo = criar_modelo(remover, perfil).fit(treino, y_treino)
        escore_teste = modelo.predict_proba(teste)[:, 1]
        resumo["variantes"][nome] = {
            "perfil": perfil,
            "removidos": list(remover),
            "validacao": {
                "ap_media": float(cv["ap"].mean()),
                "ap_desvio": float(cv["ap"].std()),
                "roc_auc_media": float(cv["roc_auc"].mean()),
                "oof": ponto_operacao(y_treino, oof, limiar),
            },
            "teste": {
                "ap": float(average_precision_score(y_teste, escore_teste)),
                "roc_auc": float(roc_auc_score(y_teste, escore_teste)),
                "no_limiar": ponto_operacao(y_teste, escore_teste, limiar),
                "limiar_0_5": ponto_operacao(y_teste, escore_teste, 0.5),
            },
        }
        if exportar:
            atributos = [name for name in SUPERVISED[perfil] if name not in remover]
            artefato["variantes"][nome] = {
                "modelo": modelo,
                "atributos": atributos,
                "limiar": limiar,
            }
        print(f"{nome}: AP teste {resumo['variantes'][nome]['teste']['ap']:.4f}, limiar {limiar}")

    pd.concat(tabelas_cv).to_csv(saida / "classificador_lexical_cv.csv", index=False)
    (saida / "classificador_lexical.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    principal = artefato["variantes"]["lexical_contrato"]
    destino_modelo.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            **principal,
            "perfil": PERFIL,
            "classe_positiva": "phishing (código 0 no rótulo original)",
            "regra_limiar": resumo["regra_limiar"],
            "semente": SEED,
            "scikit-learn": resumo["scikit-learn"],
            "variantes": artefato["variantes"],
        },
        destino_modelo,
        compress=3,
    )
    return resumo


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    resumo = executar()
    print(json.dumps(resumo["variantes"]["lexical_contrato"]["teste"], indent=2))


if __name__ == "__main__":
    main()
