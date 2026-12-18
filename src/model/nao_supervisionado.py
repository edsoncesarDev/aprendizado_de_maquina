"""Parte 3: aprendizado não supervisionado sobre a matriz preparada na Parte 1.

Uso, na raiz do repositório:  uv run python -m src.model.nao_supervisionado
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

# ---- LIGAÇÃO COM A PARTE 1: pasta gerada por `invoke preparacao` ----
DADOS = Path("data/processed/phiusiil")
SAIDA = Path("reports/nao_supervisionado")
SEED = 42  # mesma semente da Parte 1 e da Parte 2


def preparar(matriz: pd.DataFrame) -> np.ndarray:
    """log1p reduz a cauda longa das contagens; depois padroniza a escala."""
    x = matriz.drop(columns="record_id").astype(float)
    return StandardScaler().fit_transform(np.log1p(x))


def escolher_k(x: np.ndarray, valores=range(2, 11)) -> pd.DataFrame:
    linhas = []
    for k in valores:
        modelo = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(x)
        silhueta = silhouette_score(
            x, modelo.labels_, sample_size=min(10_000, len(x)), random_state=SEED
        )
        linhas.append({"k": k, "inercia": modelo.inertia_, "silhueta": silhueta})
    return pd.DataFrame(linhas)


def perfil(matriz: pd.DataFrame, grupos: np.ndarray) -> pd.DataFrame:
    """Tamanho e mediana de cada atributo por grupo, na escala original."""
    dados = matriz.drop(columns="record_id").astype(float)
    tabela = dados.groupby(grupos).median()
    tabela.insert(0, "tamanho", pd.Series(grupos).value_counts().sort_index().values)
    tabela.index.name = "grupo"
    return tabela


def confrontar(ids: pd.Series, grupos: np.ndarray, rotulos: pd.DataFrame) -> pd.DataFrame:
    """Usado só DEPOIS de fixar os grupos (0 = phishing, 1 = legítimo)."""
    juntos = pd.DataFrame({"record_id": ids.values, "grupo": grupos}).merge(
        rotulos, on="record_id", validate="one_to_one"
    )
    juntos = juntos.dropna(subset=["label"])
    tabela = pd.crosstab(juntos["grupo"], juntos["label"].astype(int))
    tabela = tabela.rename(columns={0: "phishing", 1: "legitimo"})
    tabela["fracao_phishing"] = tabela.get("phishing", 0) / tabela.sum(axis=1)
    tabela.attrs["ari"] = adjusted_rand_score(juntos["label"].astype(int), juntos["grupo"])
    return tabela


def executar(matriz: pd.DataFrame, rotulos: pd.DataFrame, saida: Path = SAIDA) -> None:
    saida.mkdir(parents=True, exist_ok=True)
    matriz = matriz.reset_index(drop=True)
    x = preparar(matriz)

    # 1. K-Means
    avaliacao = escolher_k(x)
    avaliacao.to_csv(saida / "escolha_k.csv", index=False)
    k = int(avaliacao.loc[avaliacao["silhueta"].idxmax(), "k"])
    grupos = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit_predict(x)
    perfil(matriz, grupos).to_csv(saida / "perfil_kmeans.csv")
    cruzada = confrontar(matriz["record_id"], grupos, rotulos)
    cruzada.to_csv(saida / "kmeans_vs_rotulo.csv")
    print(avaliacao.round(3).to_string(index=False))
    print(f"\nK escolhido pela silhueta: {k}\n{cruzada.round(3)}\nARI: {cruzada.attrs['ari']:.3f}")

    # 2. DBSCAN em amostra (a base inteira exige memória demais)
    amostra = np.random.default_rng(SEED).choice(len(x), min(20_000, len(x)), replace=False)
    densos = DBSCAN(eps=0.8, min_samples=20).fit_predict(x[amostra])
    perfil(matriz.iloc[amostra], densos).to_csv(saida / "perfil_dbscan.csv")
    n_grupos = len(set(densos) - {-1})
    print(f"\nDBSCAN: {n_grupos} grupos, {np.mean(densos == -1):.1%} de ruído (grupo -1)")

    # 3. PCA para visualizar os grupos do K-Means
    pca = PCA(n_components=2, random_state=SEED)
    pontos = pca.fit_transform(x)[amostra]
    plt.figure(figsize=(8, 6))
    plt.scatter(pontos[:, 0], pontos[:, 1], c=grupos[amostra], s=4, cmap="tab10", vmin=0, vmax=9)
    var = pca.explained_variance_ratio_
    plt.xlabel(f"Componente 1 ({var[0]:.0%} da variância)")
    plt.ylabel(f"Componente 2 ({var[1]:.0%} da variância)")
    plt.title(f"Grupos do K-Means (K={k})")
    plt.savefig(saida / "pca_kmeans.png", dpi=150, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    executar(
        # ---- Parte 1: matriz SEM rótulo (as 10 colunas de `UNSUPERVISED`) ----
        pd.read_parquet(DADOS / "nao_supervisionado.parquet"),
        # ---- Parte 1: rótulos, usados só na comparação final ----
        pd.read_parquet(DADOS / "rotulos_nao_supervisionado.parquet"),
    )	