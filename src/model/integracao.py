"""Parte 4 · Integração das Partes 1–3 com o eixo temporal do PhishTank.

* **Parte 1 → feed:** os atributos lexicais das URLs do feed saem de ``parse_url`` e
  ``lexical_features``, as mesmas funções do contrato (URLs tratadas só como texto).
* **Parte 3 → feed:** ``log1p`` + ``StandardScaler`` + K-Means com o K da Parte 3 e semente 42,
  reajustados na matriz não supervisionada da PhiUSIIL e exportados para ``models/``.
* **Parte 2 → feed:** o classificador lexical da Parte 4 (``src.model.lexical``) aplicado a cada
  janela. O feed só tem phishing: a taxa de detecção mede revocação, não precisão.
* **Desvio:** PSI de cada atributo entre o treino da PhiUSIIL e cada janela do feed.

Uso, na raiz do repositório (depois de ``invoke phishtank`` e ``invoke lexical``)::

    uv run invoke integracao
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.cluster import KMeans
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src.data.atributos import CATEGORICAL, LEXICAL, UNSUPERVISED, lexical_features, parse_url
from src.deployment.monitoramento import psi_por_janela
from src.model import temporal

DADOS = Path("data/processed/phiusiil")
SAIDA = Path("reports/integracao")
FIGURAS = Path("docs/imagens")
MODELO_LEXICAL = Path("models/classificador_lexical.joblib")
MODELO_KMEANS = Path("models/kmeans_lexical.joblib")
RESUMO_PARTE3 = Path("reports/nao_supervisionado/resumo.json")
SEED = 42
RECORD_ID = "record_id"
NUMERICAS = [*UNSUPERVISED, "url_scheme_is_https"]


# ---------------------------------------------------------------------------
# Atributos das URLs do feed
# ---------------------------------------------------------------------------
def atributos_lexicais(urls: pd.Series) -> pd.DataFrame:
    """Atributos do contrato para cada URL; linhas não interpretáveis ficam vazias."""
    linhas = []
    for valor in urls:
        try:
            linhas.append(lexical_features(parse_url(str(valor))) if pd.notna(valor) else {})
        except ValueError:
            linhas.append({})
    tabela = pd.DataFrame(linhas, index=urls.index, columns=list(LEXICAL))
    tabela["interpretavel"] = tabela["url_chars"].notna()
    numericas = [name for name in LEXICAL if name not in CATEGORICAL]
    # Mesmos tipos do contrato da Parte 1 (Int64 e string), como no treino do classificador.
    return tabela.astype({name: "Int64" for name in numericas} | {"url_tld": "string"})


# ---------------------------------------------------------------------------
# Parte 3: K-Means reajustado e exportado
# ---------------------------------------------------------------------------
def criar_kmeans(k: int) -> Pipeline:
    """Mesma preparação da Parte 3: log1p, padronização e K-Means (semente 42)."""
    return make_pipeline(
        FunctionTransformer(np.log1p, feature_names_out="one-to-one"),
        StandardScaler(),
        KMeans(n_clusters=k, n_init=10, random_state=SEED),
    )


def ajustar_kmeans(
    dados: Path = DADOS, resumo_parte3: Path = RESUMO_PARTE3, destino: Path = MODELO_KMEANS
) -> tuple[Pipeline, dict]:
    """Reajusta o K-Means na matriz não supervisionada completa, na ordem do arquivo."""
    k = json.loads(resumo_parte3.read_text(encoding="utf-8"))["kmeans"]["k"]
    matriz = pd.read_parquet(dados / "nao_supervisionado.parquet")
    x = matriz[list(UNSUPERVISED)].astype(float)
    modelo = criar_kmeans(k).fit(x)
    grupos = modelo[-1].labels_
    tamanhos = {str(g): int(n) for g, n in zip(*np.unique(grupos, return_counts=True))}
    medianas = x.groupby(grupos).median()
    longo = int(medianas["url_chars"].idxmax())
    info = {"k": k, "tamanhos_phiusiil": tamanhos, "grupo_urls_longas": longo}
    destino.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"modelo": modelo, "atributos": list(UNSUPERVISED), "semente": SEED, **info},
        destino,
        compress=3,
    )
    return modelo, info


# ---------------------------------------------------------------------------
# Tabelas da integração
# ---------------------------------------------------------------------------
def detectar(feed: pd.DataFrame, artefato: dict) -> pd.DataFrame:
    """Escore e decisão de cada variante do classificador lexical."""
    saida = pd.DataFrame(index=feed.index)
    validos = feed["interpretavel"]
    for nome, variante in artefato["variantes"].items():
        escore = pd.Series(np.nan, index=feed.index)
        if validos.any():
            entrada = feed.loc[validos, list(LEXICAL)]
            escore[validos] = variante["modelo"].predict_proba(entrada)[:, 1]
        saida[f"escore_{nome}"] = escore
        saida[f"detectado_{nome}"] = escore.ge(variante["limiar"]).where(validos)
    return saida


def taxa_por_janela(feed: pd.DataFrame, janelas: list[str], variantes: list[str]) -> pd.DataFrame:
    """Taxa de detecção (revocação) por janela, entre URLs interpretáveis."""
    recorte = feed[feed["janela"].isin(janelas) & feed["interpretavel"]]
    colunas = {f"detectado_{v}": "mean" for v in variantes}
    tabela = recorte.groupby("janela")[list(colunas)].agg(colunas)
    tabela.columns = [f"deteccao_{v}" for v in variantes]
    tabela.insert(0, "registros", recorte.groupby("janela").size())
    tabela["fracao_https"] = recorte.groupby("janela")["url_scheme_is_https"].mean()
    tabela["fracao_com_caminho"] = recorte["url_path_chars"].gt(1).groupby(recorte["janela"]).mean()
    return tabela.reindex(janelas).reset_index()


def deteccao_por_estrutura(feed: pd.DataFrame, janelas: list[str], variante: str) -> pd.DataFrame:
    """Detecção conforme ``https`` e caminho, os dois sinais do artefato da PhiUSIIL."""
    recorte = feed[feed["janela"].isin(janelas) & feed["interpretavel"]].copy()
    recorte["esquema"] = np.where(recorte["url_scheme_is_https"].eq(1), "https", "http")
    recorte["caminho"] = np.where(recorte["url_path_chars"].gt(1), "com caminho", "sem caminho")
    tabela = recorte.groupby(["esquema", "caminho"]).agg(
        registros=("janela", "size"), deteccao=(f"detectado_{variante}", "mean")
    )
    tabela["fracao_registros"] = tabela["registros"] / len(recorte)
    return tabela.reset_index()


def grupos_por(feed: pd.DataFrame, coluna: str, valores: list[str]) -> pd.DataFrame:
    """Proporção de URLs em cada grupo do K-Means por janela ou por marca."""
    recorte = feed[feed[coluna].isin(valores) & feed["interpretavel"]]
    tabela = pd.crosstab(recorte[coluna], recorte["grupo_kmeans"], normalize="index")
    tabela.columns = [f"fracao_grupo_{int(g)}" for g in tabela.columns]
    tabela.insert(0, "registros", recorte.groupby(coluna).size())
    return tabela.reindex(valores).reset_index()


def referencia_treino(dados: Path = DADOS) -> pd.DataFrame:
    """Atributos lexicais do treino da PhiUSIIL, com o rótulo para o recorte só phishing."""
    atributos = pd.read_parquet(dados / "atributos.parquet", columns=[RECORD_ID, *LEXICAL])
    particoes = pd.read_parquet(dados / "particoes.parquet", columns=[RECORD_ID, "split"])
    rotulos = pd.read_parquet(dados / "rotulos.parquet")
    juntos = atributos.merge(particoes, on=RECORD_ID).merge(rotulos, on=RECORD_ID)
    return juntos[juntos["split"].eq("train")].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
NOMES = {
    "lexical_contrato": "perfil lexical do contrato",
    "sem_https_e_caminho": "sem https e sem caminho",
    "so_host": "só atributos do host",
}


def figura_deteccao(tabela: pd.DataFrame, variantes: list[str], caminho: Path) -> None:
    fig = Figure(figsize=(9, 4.2), layout="constrained")
    eixo = fig.subplots()
    x = np.arange(len(tabela))
    for cor, nome in zip(temporal.CORES, variantes, strict=False):
        valores = tabela[f"deteccao_{nome}"].to_numpy()
        eixo.plot(x, valores, color=cor, linewidth=2, marker="o", markersize=5, label=NOMES[nome])
        eixo.annotate(
            f" {valores[-1]:.0%}",
            (x[-1], valores[-1]),
            fontsize=8,
            va="center",
            color=temporal.TEXTO,
            annotation_clip=False,
        )
    eixo.set_xticks(x, tabela["janela"])
    eixo.set_ylim(0, 1.05)
    eixo.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    eixo.set_ylabel("Taxa de detecção (revocação)", color=temporal.TEXTO)
    eixo.legend(frameon=False, fontsize=8, loc="lower left")
    temporal._eixo_limpo(eixo)
    eixo.grid(axis="y", color=temporal.GRADE, linewidth=0.8)
    eixo.grid(axis="x", visible=False)
    eixo.set_title(
        "Phishing do PhishTank detectado pelo classificador treinado na PhiUSIIL, por mês",
        color=temporal.TEXTO,
        loc="left",
        fontsize=10,
    )
    fig.savefig(caminho, dpi=150)


def figura_psi(tabela: pd.DataFrame, caminho: Path) -> None:
    matriz = tabela.pivot(index="atributo", columns="janela", values="psi")
    fig = Figure(figsize=(9, 4.4), layout="constrained")
    eixo = fig.subplots()
    imagem = eixo.imshow(matriz.to_numpy(), aspect="auto", cmap="Blues", vmin=0)
    eixo.set_yticks(range(len(matriz.index)), matriz.index, fontsize=8)
    eixo.set_xticks(range(len(matriz.columns)), matriz.columns, fontsize=8)
    for (i, j), valor in np.ndenumerate(matriz.to_numpy()):
        cor = "white" if valor > matriz.to_numpy().max() * 0.6 else temporal.TEXTO
        eixo.text(j, i, f"{valor:.2f}", ha="center", va="center", fontsize=7, color=cor)
    for lado in eixo.spines.values():
        lado.set_visible(False)
    fig.colorbar(imagem, ax=eixo, shrink=0.9).set_label("PSI", color=temporal.TEXTO)
    eixo.set_title(
        "PSI de cada atributo: treino da PhiUSIIL × janelas do PhishTank (> 0,25 = mudança)",
        color=temporal.TEXTO,
        loc="left",
        fontsize=10,
    )
    fig.savefig(caminho, dpi=150)


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------
def executar(
    feed_bruto: pd.DataFrame,
    manifesto: dict,
    dados: Path = DADOS,
    saida: Path = SAIDA,
    figuras: Path | None = FIGURAS,
    quantidade: int = 6,
) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    feed, _ = temporal.preparar_feed(feed_bruto, "M")
    instante = temporal.instante_snapshot(feed_bruto, manifesto)
    janelas = temporal.janelas_completas(feed, instante, "M", quantidade)
    feed = pd.concat([feed, atributos_lexicais(feed["url"])], axis="columns")

    artefato = joblib.load(MODELO_LEXICAL)
    variantes = list(artefato["variantes"])
    feed = feed.join(detectar(feed, artefato))

    kmeans, info_kmeans = ajustar_kmeans(dados)
    feed["grupo_kmeans"] = np.nan
    validos = feed["interpretavel"]
    feed.loc[validos, "grupo_kmeans"] = kmeans.predict(
        feed.loc[validos, list(UNSUPERVISED)].astype(float)
    )

    deteccao = taxa_por_janela(feed, janelas, variantes)
    estrutura = deteccao_por_estrutura(feed, janelas, "lexical_contrato")
    recorte = feed[feed["janela"].isin(janelas)]
    marcas = (
        recorte.loc[recorte["marca"].ne(temporal.SEM_MARCA), "marca"]
        .value_counts()
        .head(8)
        .index.tolist()
    )
    grupos_janela = grupos_por(feed, "janela", janelas)
    grupos_marca = grupos_por(recorte, "marca", [*marcas, temporal.SEM_MARCA])
    deteccao_marca = (
        recorte[recorte["interpretavel"] & recorte["marca"].isin([*marcas, temporal.SEM_MARCA])]
        .groupby("marca")
        .agg(registros=("phish_id", "size"), deteccao=("detectado_lexical_contrato", "mean"))
        .reindex([*marcas, temporal.SEM_MARCA])
        .reset_index()
    )

    treino = referencia_treino(dados)
    atual = feed[feed["janela"].isin(janelas) & feed["interpretavel"]]
    psi_total = psi_por_janela(treino, atual, "janela", NUMERICAS, list(CATEGORICAL))
    psi_phishing = psi_por_janela(
        treino[treino["label"].eq(0)], atual, "janela", NUMERICAS, list(CATEGORICAL)
    )
    psi_total.insert(0, "referencia", "treino completo")
    psi_phishing.insert(0, "referencia", "treino só phishing")

    deteccao.to_csv(saida / "deteccao_por_janela.csv", index=False)
    estrutura.to_csv(saida / "deteccao_por_estrutura.csv", index=False)
    deteccao_marca.to_csv(saida / "deteccao_por_marca.csv", index=False)
    grupos_janela.to_csv(saida / "kmeans_por_janela.csv", index=False)
    grupos_marca.to_csv(saida / "kmeans_por_marca.csv", index=False)
    pd.concat([psi_total, psi_phishing]).to_csv(saida / "psi_por_janela.csv", index=False)

    treino_phishing = treino[treino["label"].eq(0)]
    resumo = {
        "snapshot_sha256": manifesto["file"]["sha256"],
        "janelas": janelas,
        "registros_feed": len(feed),
        "urls_nao_interpretaveis": int((~feed["interpretavel"]).sum()),
        "registros_nas_janelas_interpretaveis": len(atual),
        "kmeans": {
            **info_kmeans,
            "fracao_feed_grupo_urls_longas": float(
                atual["grupo_kmeans"].eq(info_kmeans["grupo_urls_longas"]).mean()
            ),
        },
        "deteccao_janelas": {
            v: float(atual[f"detectado_{v}"].astype(float).mean()) for v in variantes
        },
        "limiares": {v: artefato["variantes"][v]["limiar"] for v in variantes},
        "estrutura": {
            "feed_fracao_https": float(atual["url_scheme_is_https"].mean()),
            "feed_fracao_com_caminho": float(atual["url_path_chars"].gt(1).mean()),
            "treino_phishing_fracao_https": float(treino_phishing["url_scheme_is_https"].mean()),
            "treino_phishing_fracao_com_caminho": float(
                treino_phishing["url_path_chars"].gt(1).mean()
            ),
            "treino_legitimo_fracao_https": float(
                treino.loc[treino["label"].eq(1), "url_scheme_is_https"].mean()
            ),
        },
        "psi_mudanca": {
            ref: tabela.loc[tabela["situacao"].eq("mudança"), "atributo"].unique().tolist()
            for ref, tabela in [
                ("treino completo", psi_total),
                ("treino só phishing", psi_phishing),
            ]
        },
    }
    (saida / "resumo_integracao.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if figuras is not None and janelas:
        figuras.mkdir(parents=True, exist_ok=True)
        figura_deteccao(deteccao, variantes, figuras / "13-deteccao-por-janela.png")
        figura_psi(psi_total, figuras / "14-psi-por-janela.png")
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--janelas", type=int, default=6, help="janelas mensais completas")
    args = parser.parse_args()
    feed, manifesto = temporal.carregar_snapshot()
    resumo = executar(feed, manifesto, quantidade=args.janelas)
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
