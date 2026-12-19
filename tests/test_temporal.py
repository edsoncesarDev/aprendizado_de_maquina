"""Regras do Objetivo 3, PSI e integração com dados sintéticos e inertes."""

import json

import numpy as np
import pandas as pd
import pytest

from src.deployment.monitoramento import (
    indice_estabilidade,
    indice_estabilidade_categorias,
    psi_por_janela,
    situacao_psi,
)
from src.model import temporal
from src.model.integracao import atributos_lexicais
from src.model.lexical import escolher_limiar, ponto_operacao


def _feed(linhas):
    dados = pd.DataFrame(
        linhas, columns=["phish_id", "submission_time", "verification_time", "target"]
    )
    dados["phish_id"] = dados["phish_id"].astype("Int64")
    for nome in ("submission_time", "verification_time"):
        dados[nome] = pd.to_datetime(dados[nome], utc=True)
    dados["target"] = dados["target"].astype("string")
    dados["url"] = pd.Series([f"https://caso{i}.exemplo.test/" for i in range(len(dados))])
    return dados


@pytest.fixture
def feed():
    return _feed(
        [
            (1, "2026-09-05T10:00Z", "2026-09-05T10:30Z", "PayPal"),
            (2, "2026-09-06T11:00Z", "2026-09-06T13:00Z", "paypal "),
            (3, "2026-09-07T12:00Z", "2026-09-07T12:06Z", "AT&amp;T"),
            (4, "2026-10-01T09:00Z", "2026-10-01T10:00Z", "SociÃ©tÃ© GÃ©nÃ©rale"),
            (5, "2026-10-02T09:00Z", "2026-10-02T09:30Z", "Other"),
            (5, "2026-10-03T09:00Z", "2026-10-03T09:30Z", "Other"),
            (6, "2026-10-04T09:00Z", "2026-10-04T09:30Z", "PayPal"),
            (7, "2026-11-01T09:00Z", "2026-11-01T09:10Z", "Banco Exemplo"),
            (None, "2026-10-04T09:00Z", "2026-10-04T09:30Z", "PayPal"),
        ]
    )


def test_normalizacao_de_marca_e_transparente():
    valores = pd.Series(["PayPal", " paypal", "PayPal", "AT&amp;T", "SociÃ©tÃ© GÃ©nÃ©rale"])
    valores = pd.concat([valores, pd.Series(["Other", "", None])], ignore_index=True)
    nomes, variantes = temporal.normalizar_marca(valores)
    assert nomes.tolist() == [
        "PayPal",
        "PayPal",
        "PayPal",
        "AT&T",
        "Société Générale",
        temporal.SEM_MARCA,
        temporal.SEM_MARCA,
        temporal.SEM_MARCA,
    ]
    assert variantes.to_dict("records") == [{"grafias": 2, "registros": 3, "marca": "PayPal"}]


def test_deduplicacao_por_phish_id_mantem_a_denuncia_mais_antiga(feed):
    unico, contagens = temporal.deduplicar(feed)
    assert contagens == {
        "linhas_lidas": 9,
        "sem_phish_id": 1,
        "duplicatas_removidas": 1,
        "registros": 7,
    }
    assert unico.loc[unico["phish_id"].eq(5), "submission_time"].iloc[0].day == 2


def test_janelas_completas_excluem_o_mes_do_snapshot(feed):
    dados, _ = temporal.preparar_feed(feed)
    instante = pd.Timestamp("2026-11-20T00:00Z")
    assert temporal.janelas_completas(dados, instante, quantidade=3) == ["2026-09", "2026-10"]


def test_ranking_separa_sem_marca_e_desempata_por_nome(feed):
    dados, _ = temporal.preparar_feed(feed)
    ranking = temporal.ranking_por_janela(dados, ["2026-09", "2026-10"], top=5)
    setembro = ranking[ranking["janela"].eq("2026-09")]
    assert setembro[["marca", "registros"]].values.tolist() == [["PayPal", 2], ["AT&T", 1]]
    outubro = ranking[ranking["janela"].eq("2026-10")]
    assert outubro["marca"].tolist() == ["PayPal", "Société Générale"]
    assert temporal.SEM_MARCA not in set(ranking["marca"])
    assert outubro["fracao_com_marca"].tolist() == [0.5, 0.5]
    assert outubro["fracao_janela"].round(3).tolist() == [0.333, 0.333]

    cobertura = temporal.cobertura_por_janela(dados).set_index("janela")
    assert cobertura.loc["2026-10", "sem_marca"] == 1


def test_tempo_ate_verificacao_e_sazonalidade(feed):
    dados, _ = temporal.preparar_feed(feed)
    tabela = temporal.tempo_verificacao(dados, ["2026-09"]).iloc[0]
    assert tabela["registros"] == 3 and tabela["negativos"] == 0
    assert tabela["mediana_h"] == pytest.approx(0.5)
    semana = temporal.sazonalidade(dados, ["2026-09"])
    assert semana.shape == (7, 24) and semana.to_numpy().sum() == 3
    assert semana.loc["sáb", 10] == 1  # 05/09/2026 foi um sábado


def test_executar_grava_agregados_e_figuras_sem_urls(tmp_path, feed):
    manifesto = {
        "file": {"sha256": "0" * 64},
        "request": {"requested_at_utc": "2026-11-20T00:00:00+00:00", "mode": "teste"},
    }
    resumo = temporal.executar(
        feed, manifesto, saida=tmp_path / "r", figuras=tmp_path / "f", quantidade=3
    )
    assert resumo["janelas_comparaveis"] == ["2026-09", "2026-10"]
    assert resumo["sem_marca_total"] == 1
    assert len(list((tmp_path / "f").glob("*.png"))) == 4
    for arquivo in (tmp_path / "r").iterdir():
        assert "exemplo.test" not in arquivo.read_text(encoding="utf-8")
    assert json.loads((tmp_path / "r" / "resumo_temporal.json").read_text(encoding="utf-8"))


def test_psi_detecta_mudanca_em_binario_e_contagem_com_zeros():
    referencia = np.r_[np.zeros(780), np.ones(220)]
    assert indice_estabilidade(referencia, referencia) == pytest.approx(0)
    mudou = indice_estabilidade(referencia, np.r_[np.zeros(150), np.ones(850)])
    assert situacao_psi(mudou) == "mudança"
    assert indice_estabilidade(np.zeros(100), np.r_[np.zeros(50), np.ones(50)]) > 0.25
    assert np.isnan(indice_estabilidade([], [1, 2]))
    assert indice_estabilidade_categorias(["com", "net"], ["com", "net"]) == pytest.approx(0)

    atual = pd.DataFrame({"janela": ["a", "a", "b", "b"], "x": [0, 0, 5, 6], "t": list("ccdd")})
    ref = pd.DataFrame({"x": [0, 0, 0, 1], "t": list("cccc")})
    tabela = psi_por_janela(ref, atual, "janela", ["x"], ["t"])
    assert len(tabela) == 4
    assert tabela.set_index(["janela", "atributo"]).loc[("b", "t"), "situacao"] == "mudança"


def test_atributos_do_feed_contam_urls_nao_interpretaveis():
    urls = pd.Series(["https://a.exemplo.test/x?y=1", "ftp://exemplo.test/", "texto solto", None])
    tabela = atributos_lexicais(urls)
    assert tabela["interpretavel"].tolist() == [True, False, False, False]
    assert tabela.loc[0, "url_query_chars"] == 3
    assert str(tabela["url_chars"].dtype) == "Int64"


def test_limiar_respeita_a_taxa_maxima_de_falsos_positivos():
    y = np.r_[np.zeros(100), np.ones(100)]
    escore = np.r_[np.linspace(0, 0.6, 100), np.linspace(0.3, 1, 100)]
    limiar = escolher_limiar(y, escore, max_fpr=0.01)
    ponto = ponto_operacao(y, escore, limiar)
    assert ponto["taxa_falsos_positivos"] <= 0.01
    assert ponto["fp_por_1000_legitimas"] == 1000 * ponto["taxa_falsos_positivos"]
    matriz = ponto["matriz_confusao"]
    assert sum(matriz.values()) == 200
    assert ponto["revocacao"] == matriz["vp"] / 100
