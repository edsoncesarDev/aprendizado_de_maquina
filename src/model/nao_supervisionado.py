"""Parte 3 · Aprendizado não supervisionado (Tema 4: phishing e URLs maliciosas).

Entradas, geradas pela Parte 1 em ``data/processed/phiusiil``:

* ``nao_supervisionado.parquet``: 10 atributos numéricos por URL, sem rótulo;
* ``identificadores.parquet``: texto da URL, usado só nos n-gramas;
* ``rotulos_nao_supervisionado.parquet``: rótulo, usado só DEPOIS de fixar os grupos
  (``0`` = phishing, ``1`` = legítimo).

Técnicas (as do PDF do tema que dependem só das bibliotecas já fixadas no ``uv.lock``):
K-Means, Hierárquica (Ward), DBSCAN sobre os atributos, DBSCAN sobre n-gramas de URL e PCA.
K-Prototypes e Apriori ficam de fora de propósito: exigem pacotes novos e, no caso do
Apriori, a base UCI 327.

Uso, na raiz do repositório::

    uv run python -m src.model.nao_supervisionado
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import Normalizer, StandardScaler

DADOS = Path("data/processed/phiusiil")
SAIDA = Path("reports/nao_supervisionado")
SEED = 42
RECORD_ID = "record_id"


# ---------------------------------------------------------------------------
# Preparação e utilidades
# ---------------------------------------------------------------------------
def preparar(matriz: pd.DataFrame) -> np.ndarray:
    """``log1p`` reduz a cauda longa das contagens; depois padroniza a escala."""
    x = matriz.drop(columns=RECORD_ID).astype(float)
    return StandardScaler().fit_transform(np.log1p(x))


def perfil(matriz: pd.DataFrame, grupos: np.ndarray) -> pd.DataFrame:
    """Tamanho e mediana de cada atributo por grupo, na escala original."""
    dados = matriz.drop(columns=RECORD_ID).astype(float)
    tabela = dados.groupby(grupos).median()
    tabela.insert(0, "tamanho", pd.Series(grupos).value_counts().sort_index().values)
    tabela.index.name = "grupo"
    return tabela


def confrontar(
    ids: pd.Series, grupos: np.ndarray, rotulos: pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Compara grupos e rótulos. Só deve ser chamada depois de fixar os grupos."""
    juntos = pd.DataFrame({RECORD_ID: ids.to_numpy(), "grupo": grupos}).merge(
        rotulos, on=RECORD_ID, validate="one_to_one"
    )
    juntos = juntos.dropna(subset=["label"])
    classe = juntos["label"].astype(int)
    tabela = pd.crosstab(juntos["grupo"], classe).reindex(columns=[0, 1], fill_value=0)
    tabela.columns = ["phishing", "legitimo"]
    tabela["fracao_phishing"] = tabela["phishing"] / tabela.sum(axis=1)
    medidas = {
        "ari": float(adjusted_rand_score(classe, juntos["grupo"])),
        "nmi": float(normalized_mutual_info_score(classe, juntos["grupo"])),
    }
    return tabela, medidas


def eps_por_distancia_k(z: np.ndarray, min_samples: int, quantil: float = 0.9) -> float:
    """Sugere ``eps`` pelo quantil da distância ao k-ésimo vizinho (gráfico do cotovelo)."""
    vizinhos = NearestNeighbors(n_neighbors=min_samples).fit(z)
    distancias, _ = vizinhos.kneighbors(z)
    return max(float(np.quantile(distancias[:, -1], quantil)), 1e-3)


def salvar_figura(fig: Figure, caminho: Path) -> None:
    fig.savefig(caminho, dpi=150, bbox_inches="tight")


# ---------------------------------------------------------------------------
# Técnicas
# ---------------------------------------------------------------------------
def escolher_k(x: np.ndarray, valores=range(2, 11)) -> pd.DataFrame:
    linhas = []
    for k in valores:
        modelo = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(x)
        silhueta = silhouette_score(
            x, modelo.labels_, sample_size=min(10_000, len(x)), random_state=SEED
        )
        linhas.append({"k": k, "inercia": modelo.inertia_, "silhueta": silhueta})
    return pd.DataFrame(linhas)


def rodar_kmeans(x, matriz, rotulos, saida: Path) -> tuple[np.ndarray, dict]:
    avaliacao = escolher_k(x)
    avaliacao.to_csv(saida / "escolha_k.csv", index=False)
    k = int(avaliacao.loc[avaliacao["silhueta"].idxmax(), "k"])
    grupos = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit_predict(x)
    perfil(matriz, grupos).to_csv(saida / "perfil_kmeans.csv")
    tabela, medidas = confrontar(matriz[RECORD_ID], grupos, rotulos)
    tabela.to_csv(saida / "kmeans_vs_rotulo.csv")
    print("== K-Means\n", avaliacao.round(3).to_string(index=False))
    print(f"K escolhido pela silhueta: {k}\n{tabela.round(3)}\n{medidas}\n")
    return grupos, {"k": k, "silhueta": float(avaliacao["silhueta"].max()), **medidas}


def rodar_hierarquico(xs, matriz_s, rotulos, saida: Path) -> dict:
    """Ward em amostra: a matriz de distâncias cresce com o quadrado de n."""
    linhas = []
    for k in range(2, 9):
        grupos = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(xs)
        linhas.append({"k": k, "silhueta": silhouette_score(xs, grupos)})
    avaliacao = pd.DataFrame(linhas)
    avaliacao.to_csv(saida / "hierarquico_escolha_k.csv", index=False)
    k = int(avaliacao.loc[avaliacao["silhueta"].idxmax(), "k"])
    grupos = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(xs)
    perfil(matriz_s, grupos).to_csv(saida / "perfil_hierarquico.csv")
    tabela, medidas = confrontar(matriz_s[RECORD_ID], grupos, rotulos)
    tabela.to_csv(saida / "hierarquico_vs_rotulo.csv")
    print(f"== Hierárquica (Ward, amostra de {len(xs)})\nK={k}\n{tabela.round(3)}\n{medidas}\n")
    return {"amostra": len(xs), "k": k, **medidas}


def rodar_dbscan(xs, matriz_s, rotulos, saida: Path, eps: float = 0.8, minimo: int = 20) -> dict:
    grupos = DBSCAN(eps=eps, min_samples=minimo).fit_predict(xs)
    if (grupos == -1).all():  # eps pequeno demais: usa a sugestão por k-distância
        eps = eps_por_distancia_k(xs, minimo)
        grupos = DBSCAN(eps=eps, min_samples=minimo).fit_predict(xs)
    perfil(matriz_s, grupos).to_csv(saida / "perfil_dbscan.csv")
    tabela, medidas = confrontar(matriz_s[RECORD_ID], grupos, rotulos)
    tabela.to_csv(saida / "dbscan_vs_rotulo.csv")
    ruido = float(np.mean(grupos == -1))
    n_grupos = len(set(grupos) - {-1})
    print(f"== DBSCAN (atributos, eps={eps}): {n_grupos} grupos, {ruido:.1%} ruído\n{tabela}\n")
    return {"amostra": len(xs), "eps": eps, "grupos": n_grupos, "ruido": ruido, **medidas}


def rodar_ngramas(urls: pd.Series, ids: pd.Series, rotulos, saida: Path, minimo: int = 10) -> dict:
    """DBSCAN sobre n-gramas de caracteres da URL (TF-IDF, SVD e norma unitária)."""
    vetorizador = TfidfVectorizer(
        analyzer="char", ngram_range=(3, 3), lowercase=True, sublinear_tf=True, min_df=5
    )
    matriz = vetorizador.fit_transform(urls)
    components = min(50, matriz.shape[1] - 1)
    z = TruncatedSVD(components, random_state=SEED).fit_transform(matriz)
    z = Normalizer().fit_transform(z)  # distância euclidiana em z ~ distância do cosseno
    eps = eps_por_distancia_k(z, minimo)
    grupos = DBSCAN(eps=eps, min_samples=minimo).fit_predict(z)

    tabela, medidas = confrontar(ids, grupos, rotulos)
    termos = vetorizador.get_feature_names_out()
    linhas = []
    for grupo in sorted(set(grupos)):
        media = np.asarray(matriz[grupos == grupo].mean(axis=0)).ravel()
        principais = " | ".join(repr(termos[i]) for i in np.argsort(media)[::-1][:8])
        linhas.append({"grupo": grupo, "n_gramas_principais": principais})
    tabela = tabela.join(pd.DataFrame(linhas).set_index("grupo"))
    tabela.insert(0, "tamanho", pd.Series(grupos).value_counts().sort_index().to_numpy())
    tabela.to_csv(saida / "ngramas_dbscan_grupos.csv")
    ruido = float(np.mean(grupos == -1))
    n_grupos = len(set(grupos) - {-1})
    print(
        f"== DBSCAN em n-gramas (amostra {len(urls)}, SVD {components}, eps={eps:.3f}): "
        f"{n_grupos} grupos, {ruido:.1%} ruído\n"
    )
    return {
        "amostra": len(urls),
        "eps": eps,
        "grupos": n_grupos,
        "ruido": ruido,
        **medidas,
    }


def desenhar_pca(x, grupos, amostra, k: int, saida: Path) -> dict:
    pca = PCA(n_components=2, random_state=SEED)
    pontos = pca.fit_transform(x)[amostra]
    variancia = pca.explained_variance_ratio_
    fig = Figure(figsize=(8, 6))
    eixo = fig.subplots()
    eixo.scatter(pontos[:, 0], pontos[:, 1], c=grupos[amostra], s=4, cmap="tab10", vmin=0, vmax=9)
    eixo.set_xlabel(f"Componente 1 ({variancia[0]:.0%} da variância)")
    eixo.set_ylabel(f"Componente 2 ({variancia[1]:.0%} da variância)")
    eixo.set_title(f"Grupos do K-Means (K={k})")
    salvar_figura(fig, saida / "pca_kmeans.png")
    return {"variancia_c1": float(variancia[0]), "variancia_c2": float(variancia[1])}


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------
def executar(
    matriz: pd.DataFrame,
    rotulos: pd.DataFrame,
    identificadores: pd.DataFrame,
    saida: Path = SAIDA,
    tamanho_amostra: int = 20_000,
) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    matriz = matriz.reset_index(drop=True)
    x = preparar(matriz)
    # Mesma amostra de sempre (semente 42), para comparar com execuções anteriores.
    amostra = np.random.default_rng(SEED).choice(
        len(x), min(tamanho_amostra, len(x)), replace=False
    )
    hier, ngra = amostra[:5_000], amostra[:10_000]

    resumo = {"registros": len(matriz), "semente": SEED}
    grupos, resumo["kmeans"] = rodar_kmeans(x, matriz, rotulos, saida)
    resumo["hierarquico"] = rodar_hierarquico(x[hier], matriz.iloc[hier], rotulos, saida)
    resumo["dbscan_atributos"] = rodar_dbscan(x[amostra], matriz.iloc[amostra], rotulos, saida)

    textos = matriz[[RECORD_ID]].merge(identificadores, on=RECORD_ID, how="left", validate="1:1")
    textos = textos.iloc[ngra].dropna(subset=["URL"])
    resumo["dbscan_ngramas"] = rodar_ngramas(
        textos["URL"].astype(str), textos[RECORD_ID], rotulos, saida
    )
    resumo["pca"] = desenhar_pca(x, grupos, amostra, resumo["kmeans"]["k"], saida)

    (saida / "resumo.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dados", type=Path, default=DADOS)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    args = parser.parse_args()
    executar(
        pd.read_parquet(args.dados / "nao_supervisionado.parquet"),
        pd.read_parquet(args.dados / "rotulos_nao_supervisionado.parquet"),
        pd.read_parquet(args.dados / "identificadores.parquet", columns=[RECORD_ID, "URL"]),
        args.saida,
    )
    print(f"Resultados em {args.saida}.")


if __name__ == "__main__":
    main()
