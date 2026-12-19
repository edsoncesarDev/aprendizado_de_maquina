"""App Streamlit da Parte 4: triagem de uma URL como texto e marcas imitadas por mês.

Execute na raiz do repositório com ``uv run invoke app``. O app não acessa nenhuma URL: ele lê
o texto digitado, calcula os atributos lexicais e consulta os modelos versionados em
``models/`` e os agregados em ``reports/``.
"""

import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.deployment.inferencia import RAIZ, avaliar_url, carregar_modelos

TEMPORAL = RAIZ / "reports" / "temporal"
INTEGRACAO = RAIZ / "reports" / "integracao"
NOMES = {
    "lexical_contrato": "Perfil lexical do contrato (modelo usado)",
    "sem_https_e_caminho": "Diagnóstico: sem https e sem caminho",
    "so_host": "Diagnóstico: só atributos do host",
}


def _ler_json(caminho: Path) -> dict | None:
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None


def aba_url() -> None:
    st.caption(
        "A URL é tratada só como texto: o app não acessa o endereço, não resolve DNS e não "
        "baixa a página. Não cole dados pessoais."
    )
    texto = st.text_input("URL para avaliar", placeholder="https://exemplo.test/login")
    if not texto:
        return
    resultado = avaliar_url(texto, carregar_modelos())
    if not resultado["valida"]:
        st.error(f"URL não interpretável: {resultado['erro']}")
        return

    coluna1, coluna2, coluna3 = st.columns(3)
    coluna1.metric("Escore de phishing", f"{resultado['escore']:.3f}")
    coluna2.metric("Limiar (validação)", f"{resultado['limiar']:.3f}")
    coluna3.metric("Grupo K-Means (Parte 3)", resultado["grupo"])
    if resultado["suspeita"]:
        st.warning("Acima do limiar: priorizar a revisão desta URL.")
    else:
        st.success("Abaixo do limiar: sem prioridade pelo critério lexical.")
    if resultado["grupo_urls_longas"]:
        st.info("Grupo das URLs longas com consulta, que na PhiUSIIL só continha phishing.")

    st.subheader("Ressalvas")
    for ressalva in resultado["ressalvas"]:
        st.markdown(f"- {ressalva}")

    st.subheader("Variantes do classificador")
    variantes = pd.DataFrame(resultado["variantes"]).T
    variantes.index = [NOMES.get(nome, nome) for nome in variantes.index]
    variantes["acima_do_limiar"] = variantes["escore"] >= variantes["limiar"]
    st.dataframe(variantes.round(3))

    st.subheader("Atributos lexicais calculados")
    st.dataframe(pd.Series(resultado["atributos"], name="valor").astype(str).to_frame())


def aba_marcas() -> None:
    ranking_csv = TEMPORAL / "ranking_marcas.csv"
    resumo = _ler_json(TEMPORAL / "resumo_temporal.json")
    if not ranking_csv.exists() or resumo is None:
        st.info("Rode `uv run invoke phishtank temporal` para gerar o ranking.")
        return
    ranking = pd.read_csv(ranking_csv)
    janelas = list(dict.fromkeys(ranking["janela"]))
    janela = st.selectbox("Mês da denúncia (UTC)", janelas, index=len(janelas) - 1)
    recorte = ranking[ranking["janela"].eq(janela)].set_index("marca")
    grafico = (
        alt.Chart(recorte.reset_index())
        .mark_bar(color="#257de0")
        .encode(
            x=alt.X(
                "fracao_com_marca",
                title="Participação entre denúncias com marca",
                axis=alt.Axis(format="%"),
            ),
            y=alt.Y("marca", sort="-x", title=None),
            tooltip=["marca", "registros", alt.Tooltip("fracao_com_marca", format=".1%")],
        )
    )
    st.altair_chart(grafico, use_container_width=True)
    st.dataframe(
        recorte[["posicao", "registros", "fracao_com_marca", "fracao_janela"]].round(3),
    )
    cobertura = pd.read_csv(TEMPORAL / "cobertura_por_janela.csv").set_index("janela")
    if janela in cobertura.index:
        linha = cobertura.loc[janela]
        st.caption(
            f"{int(linha['registros'])} denúncias no mês, {int(linha['com_marca'])} com marca "
            f"({linha['fracao_com_marca']:.0%}). Snapshot único do PhishTank online-valid: "
            "só phishing verificado e ainda online (meses antigos sub-representados)."
        )


def aba_monitoramento() -> None:
    deteccao_csv = INTEGRACAO / "deteccao_por_janela.csv"
    psi_csv = INTEGRACAO / "psi_por_janela.csv"
    if not deteccao_csv.exists() or not psi_csv.exists():
        st.info("Rode `uv run invoke integracao` para gerar o monitoramento.")
        return
    st.markdown("**Taxa de detecção (revocação) no PhishTank por mês**")
    deteccao = pd.read_csv(deteccao_csv).set_index("janela")
    st.line_chart(deteccao.filter(like="deteccao_"))
    st.markdown("**PSI: treino da PhiUSIIL × mês do feed** (> 0,25 = mudança forte)")
    psi = pd.read_csv(psi_csv)
    psi = psi[psi["referencia"].eq("treino completo")]
    st.dataframe(psi.pivot(index="atributo", columns="janela", values="psi").round(2))


def main() -> None:
    st.set_page_config(page_title="Triagem lexical de URLs", layout="wide")
    st.title("Triagem lexical de URLs e marcas imitadas")
    url, marcas, monitoramento = st.tabs(["Avaliar URL", "Marcas por mês", "Monitoramento"])
    with url:
        aba_url()
    with marcas:
        aba_marcas()
    with monitoramento:
        aba_monitoramento()


main()
