"""Análise exploratória descritiva da partição de treino do PhiUSIIL."""

from itertools import pairwise
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

CLASS_NAMES = {0: "Phishing (0)", 1: "Legítimo (1)"}
CLASS_COLORS = ["#B74A2A", "#24758D"]
PERCENT_LABELS = {f"pct_{label}": name for label, name in CLASS_NAMES.items()}
STRUCTURE_BINS = {
    "URLLength": [0, 16, 32, 48, 64, 96, 128, 256, np.inf],
    "DomainLength": [0, 8, 12, 16, 20, 24, 32, 64, np.inf],
    "NoOfSubDomain": [0, 1, 2, 3, 4, 5, np.inf],
}
FEATURE_LABELS = {
    "URLLength": "Comprimento da URL",
    "DomainLength": "Comprimento do domínio",
    "NoOfSubDomain": "Número de subdomínios",
    "IsHTTPS": "Uso de HTTPS",
    "URLSimilarityIndex": "Índice de similaridade da URL",
    "TLDLegitimateProb": "Prob. de legitimidade do sufixo",
    "URLCharProb": "Prob. dos caracteres da URL",
    "URLTitleMatchScore": "Correspondência URL–título",
    "HasFavicon": "Presença de ícone da página",
    "NoOfImage": "Número de imagens",
    "NoOfExternalRef": "Número de referências externas",
}


def load_training_data(prepared_dir: Path) -> pd.DataFrame:
    """Lê atributos e rótulos apenas dos IDs marcados como treino no manifesto."""
    ids = pd.read_parquet(
        prepared_dir / "particoes.parquet",
        columns=["record_id"],
        filters=[("split", "==", "train")],
    )
    if ids.empty or ids["record_id"].isna().any() or ids["record_id"].duplicated().any():
        raise ValueError("A partição de treino precisa ter IDs únicos e não vazios.")

    filters = [("record_id", "in", ids["record_id"].tolist())]
    frame = ids.set_index("record_id")
    for filename in ("atributos.parquet", "rotulos.parquet"):
        table = pd.read_parquet(prepared_dir / filename, filters=filters).set_index("record_id")
        if (
            not table.index.is_unique
            or len(table) != len(frame)
            or not table.index.isin(frame.index).all()
        ):
            raise ValueError(f"IDs de treino ausentes ou desalinhados em {filename}.")
        frame = frame.join(table, validate="one_to_one")

    if frame["label"].isna().any() or set(frame["label"]) != set(CLASS_NAMES):
        raise ValueError("A partição de treino precisa conter as duas classes válidas.")
    return frame


def _add_class_proportions(table: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    table = table.reindex(columns=CLASS_NAMES, fill_value=0)
    proportions = table.div(labels.value_counts(), axis="columns").mul(100.0)
    counts = table.rename(columns={label: f"n_{label}" for label in CLASS_NAMES})
    percentages = proportions.rename(columns={label: f"pct_{label}" for label in CLASS_NAMES})
    return pd.concat([counts, percentages], axis="columns")


def _decimal_pt_br(value: float, digits: int) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _class_distribution(train: pd.DataFrame) -> tuple[Figure, dict[str, pd.DataFrame]]:
    count = train["label"].value_counts().reindex(CLASS_NAMES)
    table = pd.DataFrame({"n": count, "pct": count.div(len(train)).mul(100)})
    table.index.name = "label"
    fig, ax = plt.subplots(figsize=(6, 3.6), layout="constrained")
    bars = ax.bar(CLASS_NAMES.values(), table["pct"], color=CLASS_COLORS, width=0.6)
    ax.bar_label(bars, labels=[f"{_decimal_pt_br(pct, 1)}%" for pct in table["pct"]], padding=3)
    ax.set(ylim=(0, 100), ylabel="% do treino", title="Distribuição dos rótulos no treino")
    return fig, {"classes_treino": table}


def _bin_labels(edges: list[float]) -> list[str]:
    """Formata intervalos de contagens inteiras com limite direito exclusivo."""
    labels = []
    for start, stop in pairwise(edges):
        if np.isinf(stop):
            labels.append(f"≥{start}")
        elif stop == start + 1:
            labels.append(str(start))
        else:
            labels.append(f"{start}–{stop - 1}")
    return labels


def _structure_and_https(train: pd.DataFrame) -> tuple[Figure, dict[str, pd.DataFrame]]:
    labels = train["label"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    summaries = {}
    for ax, (feature, edges) in zip(axes.ravel()[:3], STRUCTURE_BINS.items(), strict=True):
        intervals = pd.cut(train[feature], edges, labels=_bin_labels(edges), right=False)
        counts = pd.crosstab(intervals, labels, dropna=False)
        table = _add_class_proportions(counts, labels)
        summaries[feature] = table
        table[list(PERCENT_LABELS)].rename(columns=PERCENT_LABELS).plot.bar(
            ax=ax, color=CLASS_COLORS, rot=0, legend=False
        )
        ax.set(title=FEATURE_LABELS[feature], xlabel="", ylabel="% dentro da classe")
        ax.tick_params(axis="x", labelsize=8)

    https = pd.crosstab(train["IsHTTPS"], labels).reindex([0, 1], fill_value=0)
    https = _add_class_proportions(https, labels)
    ax = axes[1, 1]
    https[list(PERCENT_LABELS)].rename(columns=PERCENT_LABELS).plot.bar(
        ax=ax, color=CLASS_COLORS, rot=0
    )
    ax.set(title=FEATURE_LABELS["IsHTTPS"], xlabel="", ylabel="% dentro da classe", ylim=(0, 100))
    ax.set_xticks([0, 1], ["Sem HTTPS", "Com HTTPS"])
    ax.legend(title="Classe")
    histogram = pd.concat(summaries, names=["atributo", "intervalo"])
    return fig, {"estrutura_treino": histogram, "https_treino": https}


def _top_level_domains(train: pd.DataFrame) -> tuple[Figure, dict[str, pd.DataFrame]]:
    tlds = train["TLD"].str.lower()
    dns_label = tlds.str.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", na=False)
    safe_tlds = tlds[dns_label].map(lambda value: f".{value}")
    common = safe_tlds.value_counts().sort_index().sort_values(ascending=False, kind="stable")
    top = common.head(8).index
    categories = safe_tlds.reindex(train.index)
    categories = categories.where(categories.isin(top), "Outros sufixos")
    categories = categories.where(dns_label, "Fora do formato")
    counts = pd.crosstab(categories, train["label"]).reindex(
        [*top, "Outros sufixos", "Fora do formato"], fill_value=0
    )
    counts.index.name = "categoria"
    table = _add_class_proportions(counts, train["label"])
    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    table[list(PERCENT_LABELS)].rename(columns=PERCENT_LABELS).plot.barh(ax=ax, color=CLASS_COLORS)
    ax.invert_yaxis()
    ax.set(title="Sufixos mais frequentes no treino", xlabel="% dentro da classe", ylabel="")
    ax.legend(title="Classe")
    return fig, {"tld_treino": table}


def _rank_associations(train: pd.DataFrame) -> tuple[Figure, dict[str, pd.DataFrame]]:
    table = train[list(FEATURE_LABELS)].corr(method="spearman")
    table.index.name = "atributo"
    fig, ax = plt.subplots(figsize=(10.5, 8), layout="constrained")
    heat = ax.imshow(table, cmap="RdBu", vmin=-1, vmax=1)
    labels = [FEATURE_LABELS[feature] for feature in table.columns]
    ax.set_xticks(range(len(table)), labels, rotation=45, ha="right", fontsize=9)
    ax.set_yticks(range(len(table)), labels, fontsize=9)
    ax.set_title("Associação entre atributos no treino")
    fig.colorbar(
        heat,
        ax=ax,
        label="Correlação de Spearman",
        shrink=0.8,
        format=FuncFormatter(lambda value, _: _decimal_pt_br(value, 2)),
    )
    for line in range(len(table)):
        for column in range(len(table)):
            value = table.iat[line, column]
            label = _decimal_pt_br(value, 2) if np.isfinite(value) else "—"
            color = "white" if abs(value) >= 0.65 else "#1B1B1B"
            ax.text(column, line, label, ha="center", va="center", color=color, fontsize=8)
    return fig, {"spearman_treino": table}


def _url_similarity(train: pd.DataFrame) -> tuple[Figure, dict[str, pd.DataFrame]]:
    scores = train["URLSimilarityIndex"]
    intervals = pd.cut(
        scores,
        bins=[-np.inf, 0, 25, 50, 75, 90, 99, 100, np.inf],
        labels=["<0", "0–<25", "25–<50", "50–<75", "75–<90", "90–<99", "99–<100", "≥100"],
        right=False,
    )
    scores_at_100 = scores.eq(100).rename("igual_a_100")
    counts = pd.crosstab(intervals, train["label"], dropna=False)
    counts.index.name = "intervalo"
    histogram = _add_class_proportions(counts, train["label"])
    exact = pd.crosstab(scores_at_100, train["label"]).reindex([False, True], fill_value=0)
    exact = _add_class_proportions(exact, train["label"])

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7), layout="constrained")
    for table, ax in zip((histogram, exact), axes, strict=True):
        table[list(PERCENT_LABELS)].rename(columns=PERCENT_LABELS).plot.bar(
            ax=ax, color=CLASS_COLORS, legend=ax is axes[0], rot=0
        )
        ax.set(ylim=(0, 100), ylabel="% dentro da classe", xlabel="")
        ax.tick_params(axis="x", labelsize=8)
    axes[0].set(title="Distribuição do índice", xlabel=FEATURE_LABELS["URLSimilarityIndex"])
    axes[0].legend(title="Classe")
    axes[1].set_title("Concentração no valor exato 100")
    axes[1].set_xticks([0, 1], ["Diferente de 100", "Igual a 100"])
    return fig, {"similaridade_treino": histogram, "similaridade_100_treino": exact}


def _numeric_summary(train: pd.DataFrame) -> pd.DataFrame:
    summaries = {}
    for label in CLASS_NAMES:
        sample = train.loc[train["label"].eq(label)].drop(columns="label")
        features = sample.select_dtypes(include=["number", "bool"])
        summaries[label] = features.describe(percentiles=[0.01, 0.25, 0.5, 0.75, 0.99]).T
    return pd.concat(summaries, names=["label", "atributo"])


def _url_contrasts(train: pd.DataFrame) -> pd.DataFrame:
    indicators = pd.DataFrame(
        {
            "URLLength difere do comprimento literal": train["URLLength"].ne(train["url_chars"]),
            "DomainLength difere do comprimento do host normalizado": train["DomainLength"].ne(
                train["url_host_chars"]
            ),
            "IsHTTPS difere do esquema no texto": train["IsHTTPS"].ne(train["url_scheme_is_https"]),
            "Esquema https no texto": train["url_scheme_is_https"].eq(1),
            "Caminho com mais de 1 caractere": train["url_path_chars"].gt(1),
            "Consulta não vazia": train["url_query_chars"].gt(0),
        }
    )
    table = indicators.groupby(train["label"]).sum().T
    table.index.name = "indicador"
    return _add_class_proportions(table, train["label"])


def generate_eda(
    train: pd.DataFrame, tables_dir: Path, figures_dir: Path
) -> dict[str, pd.DataFrame]:
    """Grava as figuras e suas tabelas de origem e devolve os agregados para o notebook."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    charts = {
        "01-classes-treino.png": _class_distribution,
        "02-estrutura-e-https.png": _structure_and_https,
        "03-tld.png": _top_level_domains,
        "04-associacoes.png": _rank_associations,
        "05-similaridade.png": _url_similarity,
    }
    tables = {
        "estatisticas_treino": _numeric_summary(train),
        "contrastes_url_treino": _url_contrasts(train),
    }
    for filename, analysis in charts.items():
        figure, data = analysis(train)
        try:
            figure.savefig(figures_dir / filename, dpi=160)
        finally:
            plt.close(figure)
        tables.update(data)
    for name, table in tables.items():
        table.to_csv(tables_dir / f"{name}.csv")
    return tables
