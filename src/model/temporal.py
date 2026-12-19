"""Parte 4 · Objetivo 3: marcas imitadas ao longo do tempo no PhishTank ``online-valid``.

Regras explícitas usadas em todas as tabelas:

* **deduplicação:** uma linha por ``phish_id``; havendo repetição, fica a de
  ``submission_time`` mais antigo. Linhas sem ``phish_id`` válido são descartadas e contadas;
* **fuso:** todos os horários em UTC, como publicados no feed;
* **janela:** período de calendário de ``submission_time`` (data da denúncia, não do início da
  campanha). Só entram janelas completas, anteriores à do instante do snapshot;
* **marca:** ``target`` com entidades HTML decodificadas (``&amp;`` → ``&``), UTF-8 codificado
  duas vezes consertado (``SociÃ©tÃ©`` → ``Société``), sem espaços nas pontas e com espaços
  internos colapsados; grafias que diferem só em maiúsculas/minúsculas são unidas e exibidas
  pela grafia mais frequente. ``Other`` e valores vazios formam a categoria ``(sem marca)``,
  sempre separada do ranking.

Nenhuma tabela ou figura contém URLs: só contagens e proporções.

Uso, na raiz do repositório::

    uv run invoke temporal
"""

import argparse
import html
import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from src.data.phishtank import CSV_NAME, EXTERNAL_DIR, read_feed, snapshots, validate_snapshot

SAIDA = Path("reports/temporal")
FIGURAS = Path("docs/imagens")
SEM_MARCA = "(sem marca)"
OUTRA = "Other"
DIAS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")

# Paleta de referência (skill de visualização): azul para série única, sequencial em azuis.
COR = "#257de0"
CORES = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
TEXTO = "#191919"
TEXTO_2 = "#666666"
GRADE = "#e6e6e6"


# ---------------------------------------------------------------------------
# Regras de limpeza
# ---------------------------------------------------------------------------
def _consertar(texto: str) -> str:
    """Decodifica entidades HTML e desfaz UTF-8 lido como Latin-1, quando for o caso."""
    texto = html.unescape(texto)
    try:
        reparado = texto.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        reparado = texto
    return " ".join(reparado.split())


def limpar_marca(valores: pd.Series) -> pd.Series:
    """Texto da marca consertado; ``Other`` e vazio viram ausentes."""
    texto = valores.astype("string")
    unicos = {v: _consertar(v) for v in texto.dropna().unique()}
    limpo = texto.map(unicos, na_action="ignore").astype("string")
    return limpo.where(limpo.ne("") & limpo.str.casefold().ne(OUTRA.casefold()))


def chave_marca(valores: pd.Series) -> pd.Series:
    """Chave de comparação: texto consertado e sem diferença de caixa."""
    return limpar_marca(valores).str.casefold()


def normalizar_marca(valores: pd.Series) -> tuple[pd.Series, pd.DataFrame]:
    """Nome normalizado por registro e a tabela das grafias unidas (para auditoria)."""
    limpo = limpar_marca(valores)
    chave = limpo.str.casefold()
    tabela = pd.DataFrame({"chave": chave, "grafia": limpo}).dropna()
    contagem = tabela.value_counts(["chave", "grafia"]).rename("registros").reset_index()
    exibicao = contagem.sort_values(["chave", "registros", "grafia"], ascending=[True, False, True])
    exibicao = exibicao.drop_duplicates("chave").set_index("chave")["grafia"]
    nomes = chave.map(exibicao).fillna(SEM_MARCA).astype("string")
    variantes = (
        contagem.groupby("chave")
        .agg(grafias=("grafia", "nunique"), registros=("registros", "sum"))
        .join(exibicao.rename("marca"))
        .reset_index(drop=True)
    )
    return nomes, variantes[variantes["grafias"].gt(1)].sort_values("registros", ascending=False)


def deduplicar(feed: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Uma linha por ``phish_id`` (a de denúncia mais antiga)."""
    validos = feed[feed["phish_id"].notna()]
    ordenado = validos.sort_values(["phish_id", "submission_time"], na_position="last")
    unico = ordenado.drop_duplicates("phish_id", keep="first").reset_index(drop=True)
    return unico, {
        "linhas_lidas": len(feed),
        "sem_phish_id": len(feed) - len(validos),
        "duplicatas_removidas": len(validos) - len(unico),
        "registros": len(unico),
    }


def preparar_feed(feed: pd.DataFrame, freq: str = "M") -> tuple[pd.DataFrame, dict]:
    """Deduplica, normaliza marcas e cria colunas de janela, dia da semana e hora (UTC)."""
    dados, contagens = deduplicar(feed)
    dados["marca"], variantes = normalizar_marca(dados["target"])
    envio = dados["submission_time"]
    dados["janela"] = envio.dt.tz_convert(None).dt.to_period(freq).astype("string")
    dados["dia_semana"] = envio.dt.dayofweek
    dados["hora"] = envio.dt.hour
    dados["horas_ate_verificacao"] = (
        dados["verification_time"] - dados["submission_time"]
    ).dt.total_seconds() / 3600
    contagens["submission_time_invalido"] = int(envio.isna().sum())
    contagens["marcas_unidas_por_caixa"] = len(variantes)
    return dados, {"contagens": contagens, "variantes": variantes}


def janelas_completas(
    dados: pd.DataFrame, instante: pd.Timestamp, freq: str = "M", quantidade: int = 6
) -> list[str]:
    """As ``quantidade`` janelas completas mais recentes antes da janela do snapshot."""
    atual = instante.tz_convert(None).to_period(freq)
    periodos = pd.period_range(end=atual - 1, periods=quantidade, freq=freq)
    presentes = set(dados["janela"].dropna())
    return [str(p) for p in periodos if str(p) in presentes]


# ---------------------------------------------------------------------------
# Tabelas agregadas
# ---------------------------------------------------------------------------
def cobertura_por_janela(dados: pd.DataFrame) -> pd.DataFrame:
    """Registros, com marca e sem marca em cada janela (todas as janelas do feed)."""
    tabela = (
        dados.dropna(subset=["janela"])
        .assign(com_marca=lambda d: d["marca"].ne(SEM_MARCA))
        .groupby("janela")
        .agg(registros=("phish_id", "size"), com_marca=("com_marca", "sum"))
    )
    tabela["sem_marca"] = tabela["registros"] - tabela["com_marca"]
    tabela["fracao_com_marca"] = tabela["com_marca"] / tabela["registros"]
    return tabela.reset_index()


def ranking_por_janela(dados: pd.DataFrame, janelas: list[str], top: int = 10) -> pd.DataFrame:
    """Top marcas por janela, sem a categoria ``(sem marca)``, com participação."""
    linhas = []
    for janela in janelas:
        recorte = dados[dados["janela"].eq(janela)]
        com_marca = recorte[recorte["marca"].ne(SEM_MARCA)]
        contagem = com_marca["marca"].value_counts()
        # Empates: ordem alfabética, para o ranking ser reproduzível.
        contagem = contagem.rename_axis("marca").reset_index(name="registros")
        contagem = contagem.sort_values(["registros", "marca"], ascending=[False, True])
        for posicao, linha in enumerate(contagem.head(top).itertuples(index=False), start=1):
            linhas.append(
                {
                    "janela": janela,
                    "posicao": posicao,
                    "marca": linha.marca,
                    "registros": int(linha.registros),
                    "fracao_com_marca": linha.registros / len(com_marca),
                    "fracao_janela": linha.registros / len(recorte),
                }
            )
    return pd.DataFrame(linhas)


def evolucao_marcas(dados: pd.DataFrame, janelas: list[str], marcas: list[str]) -> pd.DataFrame:
    """Contagem de cada marca em cada janela (zero quando ausente)."""
    recorte = dados[dados["janela"].isin(janelas)]
    tabela = pd.crosstab(recorte["janela"], recorte["marca"])
    return tabela.reindex(index=janelas, columns=marcas, fill_value=0)


def sazonalidade(dados: pd.DataFrame, janelas: list[str]) -> pd.DataFrame:
    """Denúncias por dia da semana × hora (UTC) nas janelas comparáveis."""
    recorte = dados[dados["janela"].isin(janelas)]
    tabela = pd.crosstab(recorte["dia_semana"], recorte["hora"])
    tabela = tabela.reindex(index=range(7), columns=range(24), fill_value=0)
    tabela.index = list(DIAS)
    return tabela


def tempo_verificacao(dados: pd.DataFrame, janelas: list[str]) -> pd.DataFrame:
    """Horas entre denúncia e verificação: quantis por janela."""
    linhas = []
    for janela in janelas:
        horas = dados.loc[dados["janela"].eq(janela), "horas_ate_verificacao"].dropna()
        linhas.append(
            {
                "janela": janela,
                "registros": len(horas),
                "negativos": int(horas.lt(0).sum()),
                "p25_h": float(horas.quantile(0.25)),
                "mediana_h": float(horas.median()),
                "p75_h": float(horas.quantile(0.75)),
                "p90_h": float(horas.quantile(0.90)),
                "ate_1h": float(horas.le(1).mean()),
            }
        )
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------------------
# Figuras (só agregados)
# ---------------------------------------------------------------------------
def _eixo_limpo(eixo) -> None:
    for lado in ("top", "right"):
        eixo.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        eixo.spines[lado].set_color(TEXTO_2)
    eixo.tick_params(colors=TEXTO_2, labelcolor=TEXTO)
    eixo.grid(axis="x", color=GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)


def figura_ranking(ranking: pd.DataFrame, caminho: Path, top: int = 8) -> None:
    janelas = list(dict.fromkeys(ranking["janela"]))
    colunas = min(3, len(janelas))
    linhas = int(np.ceil(len(janelas) / colunas))
    fig = Figure(figsize=(4.2 * colunas, 3.0 * linhas), layout="constrained")
    eixos = np.atleast_1d(fig.subplots(linhas, colunas, squeeze=False)).ravel()
    maximo = ranking["fracao_com_marca"].max()
    for eixo, janela in zip(eixos, janelas, strict=False):
        recorte = ranking[ranking["janela"].eq(janela)].head(top).iloc[::-1]
        eixo.barh(recorte["marca"], recorte["fracao_com_marca"], color=COR, height=0.6)
        for y, (valor, n) in enumerate(zip(recorte["fracao_com_marca"], recorte["registros"])):
            eixo.text(valor, y, f" {valor:.0%} ({n})", va="center", fontsize=7, color=TEXTO)
        eixo.set_xlim(0, maximo * 1.35)
        eixo.set_title(janela, fontsize=10, color=TEXTO, loc="left")
        eixo.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        eixo.tick_params(axis="y", labelsize=8)
        _eixo_limpo(eixo)
    for eixo in eixos[len(janelas) :]:
        eixo.set_visible(False)
    fig.suptitle(
        "Participação das marcas entre as denúncias com marca, por mês (UTC)",
        fontsize=11,
        color=TEXTO,
    )
    fig.savefig(caminho, dpi=150)


def figura_evolucao(evolucao: pd.DataFrame, caminho: Path) -> None:
    fig = Figure(figsize=(9, 4.2), layout="constrained")
    eixo = fig.subplots()
    x = np.arange(len(evolucao.index))
    for cor, marca in zip(CORES, evolucao.columns, strict=False):
        valores = evolucao[marca].to_numpy()
        eixo.plot(x, valores, color=cor, linewidth=2, marker="o", markersize=5, label=marca)

    eixo.set_xticks(x, evolucao.index)
    eixo.set_ylabel("Denúncias (phish_id únicos)", color=TEXTO)
    eixo.legend(frameon=False, fontsize=8, loc="upper left")
    _eixo_limpo(eixo)
    eixo.grid(axis="y", color=GRADE, linewidth=0.8)
    eixo.grid(axis="x", visible=False)
    eixo.set_title("Marcas mais imitadas ao longo dos meses", color=TEXTO, loc="left")
    fig.savefig(caminho, dpi=150)


def figura_sazonalidade(tabela: pd.DataFrame, caminho: Path) -> None:
    fig = Figure(figsize=(10, 3.4), layout="constrained")
    eixo = fig.subplots()
    imagem = eixo.imshow(tabela.to_numpy(), aspect="auto", cmap="Blues")
    eixo.set_yticks(range(7), tabela.index)
    eixo.set_xticks(range(0, 24, 2), [f"{h:02d}h" for h in range(0, 24, 2)])
    eixo.set_xlabel("Hora da denúncia (UTC)", color=TEXTO)
    eixo.tick_params(colors=TEXTO_2, labelcolor=TEXTO)
    for lado in eixo.spines.values():
        lado.set_visible(False)
    barra = fig.colorbar(imagem, ax=eixo, shrink=0.9)
    barra.set_label("Denúncias", color=TEXTO)
    eixo.set_title("Denúncias por dia da semana e hora (UTC)", color=TEXTO, loc="left")
    fig.savefig(caminho, dpi=150)


def _duracao(horas: float) -> str:
    if horas < 1:
        return f"{horas * 60:.0f} min"
    return f"{horas:.1f} h".replace(".", ",")


def figura_verificacao(tabela: pd.DataFrame, caminho: Path) -> None:
    fig = Figure(figsize=(8, 3.6), layout="constrained")
    eixo = fig.subplots()
    y = np.arange(len(tabela))
    eixo.hlines(y, tabela["p25_h"], tabela["p75_h"], color=COR, linewidth=2, alpha=0.5)
    eixo.plot(tabela["mediana_h"], y, "o", color=COR, markersize=8)
    for posicao, linha in zip(y, tabela.itertuples(index=False), strict=True):
        eixo.text(
            linha.p75_h,
            posicao,
            f"  mediana {_duracao(linha.mediana_h)}",
            va="center",
            fontsize=8,
            color=TEXTO,
        )
    eixo.set_yticks(y, tabela["janela"])
    eixo.set_xscale("log")
    marcas = [1 / 12, 0.25, 1, 4, 12, 48]
    eixo.set_xticks(marcas, ["5 min", "15 min", "1 h", "4 h", "12 h", "48 h"])
    eixo.minorticks_off()
    eixo.set_xlim(1 / 20, 100)
    eixo.set_xlabel("Horas entre denúncia e verificação (faixa = p25 a p75)", color=TEXTO)
    _eixo_limpo(eixo)
    eixo.set_title("Tempo até a verificação, por mês de denúncia", color=TEXTO, loc="left")
    fig.savefig(caminho, dpi=150)


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------
def carregar_snapshot(base: Path = EXTERNAL_DIR) -> tuple[pd.DataFrame, dict]:
    """Lê o snapshot mais recente já validado. Nunca acessa a rede."""
    pastas = snapshots(base)
    if not pastas:
        raise FileNotFoundError(
            "Nenhum snapshot do PhishTank. Rode `uv run invoke phishtank` (ou com --arquivo)."
        )
    manifesto = validate_snapshot(pastas[-1])
    return read_feed(pastas[-1] / CSV_NAME), manifesto


def instante_snapshot(feed: pd.DataFrame, manifesto: dict) -> pd.Timestamp:
    """Instante de referência: o maior horário publicado no próprio feed."""
    candidatos = [feed["submission_time"].max(), feed["verification_time"].max()]
    return max(c for c in candidatos if pd.notna(c))


def executar(
    feed: pd.DataFrame,
    manifesto: dict,
    saida: Path = SAIDA,
    figuras: Path | None = FIGURAS,
    freq: str = "M",
    quantidade: int = 6,
    top: int = 10,
) -> dict:
    saida.mkdir(parents=True, exist_ok=True)
    dados, extras = preparar_feed(feed, freq)
    instante = instante_snapshot(feed, manifesto)
    janelas = janelas_completas(dados, instante, freq, quantidade)
    cobertura = cobertura_por_janela(dados)
    ranking = ranking_por_janela(dados, janelas, top)
    recorte = dados[dados["janela"].isin(janelas)]
    principais = (
        recorte.loc[recorte["marca"].ne(SEM_MARCA), "marca"].value_counts().head(5).index.tolist()
    )
    evolucao = evolucao_marcas(dados, janelas, principais)
    semana_hora = sazonalidade(dados, janelas)
    verificacao = tempo_verificacao(dados, janelas)

    cobertura.to_csv(saida / "cobertura_por_janela.csv", index=False)
    ranking.to_csv(saida / "ranking_marcas.csv", index=False)
    evolucao.to_csv(saida / "evolucao_marcas.csv")
    semana_hora.to_csv(saida / "sazonalidade_semana_hora.csv")
    verificacao.to_csv(saida / "tempo_verificacao.csv", index=False)
    extras["variantes"].to_csv(saida / "marcas_unidas.csv", index=False)

    com_marca_janelas = recorte["marca"].ne(SEM_MARCA)
    por_dia = semana_hora.sum(axis=1)
    resumo = {
        "regras": {
            "deduplicacao": "uma linha por phish_id, a de submission_time mais antigo",
            "fuso": "UTC",
            "janela": f"período {freq} de submission_time; só janelas completas",
            "marca": "strip + espaços colapsados + união sem caixa; Other/vazio = (sem marca)",
        },
        "snapshot": {
            "sha256": manifesto["file"]["sha256"],
            "obtido_em_utc": manifesto["request"]["requested_at_utc"],
            "modo": manifesto["request"].get("mode"),
            "instante_referencia": instante.isoformat(),
        },
        **extras["contagens"],
        "periodo": {
            "submission_min": dados["submission_time"].min().isoformat(),
            "submission_max": dados["submission_time"].max().isoformat(),
        },
        "fracao_com_marca_total": float(dados["marca"].ne(SEM_MARCA).mean()),
        "sem_marca_total": int(dados["marca"].eq(SEM_MARCA).sum()),
        "marcas_distintas": int(dados.loc[dados["marca"].ne(SEM_MARCA), "marca"].nunique()),
        "janelas_comparaveis": janelas,
        "registros_nas_janelas": len(recorte),
        "fracao_com_marca_janelas": float(com_marca_janelas.mean()) if len(recorte) else 0.0,
        "fracao_registros_nas_janelas": len(recorte) / len(dados) if len(dados) else 0.0,
        "marcas_principais": principais,
        "dia_semana_mais_denuncias": str(por_dia.idxmax()) if por_dia.sum() else None,
        "dia_semana_menos_denuncias": str(por_dia.idxmin()) if por_dia.sum() else None,
        "verificacao_mediana_h_janelas": float(recorte["horas_ate_verificacao"].median()),
    }
    (saida / "resumo_temporal.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if figuras is not None and janelas:
        figuras.mkdir(parents=True, exist_ok=True)
        figura_ranking(ranking, figuras / "09-ranking-marcas.png")
        figura_evolucao(evolucao, figuras / "10-evolucao-marcas.png")
        figura_sazonalidade(semana_hora, figuras / "11-sazonalidade.png")
        figura_verificacao(verificacao, figuras / "12-tempo-verificacao.png")
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--janelas", type=int, default=6, help="janelas mensais completas")
    args = parser.parse_args()
    feed, manifesto = carregar_snapshot()
    resumo = executar(feed, manifesto, quantidade=args.janelas)
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
