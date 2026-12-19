"""Coleta e leitura do PhishTank com arquivos sintéticos e inertes (sem rede)."""

import bz2
import json
from email.message import Message
from urllib.error import HTTPError

import pytest

from src.data import phishtank

CABECALHO = ",".join(phishtank.COLUMNS)
LINHAS = [
    "101,https://login.exemplo.test/conta,https://portal.test/101,"
    "2026-11-02T10:00:00+00:00,yes,2026-11-02T10:12:00+00:00,yes,Other",
    "102,http://192.0.2.10/entrar,https://portal.test/102,"
    "2026-11-03T23:30:00+00:00,yes,2026-11-04T01:00:00+00:00,yes,Banco Exemplo",
    "103,https://exemplo.invalid/,https://portal.test/103,"
    "2026-12-01T08:00:00+00:00,yes,2026-12-01T08:05:00+00:00,yes,",
]


@pytest.fixture
def arquivo(tmp_path):
    caminho = tmp_path / "origem" / "verified_online.csv"
    caminho.parent.mkdir()
    caminho.write_text("\n".join([CABECALHO, *LINHAS]) + "\n", encoding="utf-8")
    return caminho


def test_importa_publica_manifesto_e_reexecucao_so_valida(tmp_path, arquivo, monkeypatch):
    base = tmp_path / "phishtank"
    pasta, manifesto = phishtank.coletar(base, arquivo=arquivo)
    assert (pasta / phishtank.CSV_NAME).exists()
    assert manifesto["file"]["sha256"] == phishtank.sha256_file(pasta / phishtank.CSV_NAME)
    assert manifesto["request"]["csv_header_ok"] is True
    gravado = json.loads((pasta / phishtank.MANIFEST_NAME).read_text(encoding="utf-8"))
    assert gravado == manifesto

    def proibido(*_):
        raise AssertionError("a reexecução não pode acessar a rede")

    monkeypatch.setattr(phishtank, "_download", proibido)
    mesma, validado = phishtank.coletar(base)
    assert mesma == pasta and validado == manifesto


def test_snapshot_alterado_e_rejeitado(tmp_path, arquivo):
    pasta, _ = phishtank.coletar(tmp_path / "phishtank", arquivo=arquivo)
    with (pasta / phishtank.CSV_NAME).open("a", encoding="utf-8") as stream:
        stream.write("104,https://x.test/,https://portal.test/104,,yes,,yes,Other\n")
    with pytest.raises(ValueError, match="difere do manifesto"):
        phishtank.validate_snapshot(pasta)


def test_importa_bz2_e_rejeita_cabecalho_errado(tmp_path, arquivo):
    compactado = tmp_path / "online-valid.csv.bz2"
    compactado.write_bytes(bz2.compress(arquivo.read_bytes()))
    pasta, _ = phishtank.coletar(tmp_path / "a", arquivo=compactado)
    assert phishtank.read_feed(pasta / phishtank.CSV_NAME).shape == (3, 8)

    errado = tmp_path / "errado.csv"
    errado.write_text("id,url\n1,https://x.test/\n", encoding="utf-8")
    with pytest.raises(ValueError, match="cabeçalho"):
        phishtank.coletar(tmp_path / "b", arquivo=errado)
    assert phishtank.snapshots(tmp_path / "b") == []


def test_recusa_do_servidor_nao_tem_nova_tentativa(tmp_path, monkeypatch):
    chamadas = []

    class Abridor:
        def open(self, request, timeout):
            chamadas.append(request.full_url)
            cabecalhos = Message()
            cabecalhos["X-Request-Limit"] = "75"
            raise HTTPError(request.full_url, 429, "Too Many Requests", cabecalhos, None)

    monkeypatch.setattr(phishtank, "build_opener", lambda *_: Abridor())
    with pytest.raises(RuntimeError, match="429"):
        phishtank.coletar(tmp_path / "phishtank")
    assert chamadas == [phishtank.SOURCE]
    assert phishtank.snapshots(tmp_path / "phishtank") == []


def test_leitura_tipada_e_relatorio_sem_urls(arquivo):
    dados = phishtank.read_feed(arquivo)
    assert str(dados["phish_id"].dtype) == "Int64"
    assert str(dados["submission_time"].dt.tz) == "UTC"
    assert dados["target"].isna().sum() == 1

    relatorio = phishtank.quality_report(dados)
    assert relatorio["rows"] == 3
    assert relatorio["duplicate_phish_id_extra"] == 0
    assert relatorio["target_informed"] == 1
    assert relatorio["target_other"] == 1
    assert relatorio["target_missing"] == 1
    assert relatorio["submission_time"]["min"] == "2026-11-02T10:00:00+00:00"
    assert relatorio["verification_before_submission"] == 0
    assert "exemplo" not in json.dumps(relatorio)


def test_sem_snapshot_a_leitura_nao_baixa(tmp_path):
    from src.model.temporal import carregar_snapshot

    with pytest.raises(FileNotFoundError):
        carregar_snapshot(tmp_path / "vazio")
