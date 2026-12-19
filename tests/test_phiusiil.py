"""Casos sintéticos e inertes para a ingestão e o contrato PhiUSIIL."""

import json
from zipfile import ZipFile

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from src.data import ingestao
from src.data.atributos import (
    SIMILARITY,
    SUPERVISED,
    UNSUPERVISED,
    build_preprocessor,
    domain_key,
    parse_url,
)
from src.data.esquema import DTYPES, RECORD_ID, SOURCE_COLUMNS, TARGET, read_source, validate_schema
from src.data.preparacao import preparacao, prepare_records


@pytest.fixture
def source_data():
    rows = []
    for domain in ("example.com", "example.net", "example.org", "example.test", "example.invalid"):
        for label in (0, 1):
            url = f"https://{domain}/pagina-{label}"
            rows.append(
                dict.fromkeys(SOURCE_COLUMNS, 0)
                | {
                    "FILENAME": f"registro-{len(rows)}.txt",
                    "URL": url,
                    "URLLength": len(url),
                    "Domain": domain,
                    "DomainLength": len(domain),
                    "TLD": "na",
                    "Title": "Exemplo fictício",
                    "IsHTTPS": 1,
                    TARGET: label,
                }
            )
    return pd.DataFrame(rows, columns=SOURCE_COLUMNS).astype(DTYPES)


@pytest.fixture
def sample_archive(source_data, tmp_path, monkeypatch):
    csv = tmp_path / ingestao.CSV_NAME
    source_data.to_csv(csv, encoding="utf-8-sig", index=False)
    archive = tmp_path / "oficial-simulado.zip"
    with ZipFile(archive, "w") as compressed:
        compressed.write(csv, arcname=ingestao.CSV_NAME)
    monkeypatch.setattr(
        ingestao,
        "CHECKSUMS",
        {
            ingestao.ZIP_NAME: ingestao.sha256_file(archive),
            ingestao.CSV_NAME: ingestao.sha256_file(csv),
        },
    )
    return archive


def test_csv_tipos_e_na_literal(source_data, tmp_path):
    source_data.loc[0, "NoOfImage"] = pd.NA
    source_data.loc[0, "Title"] = pd.NA
    path = tmp_path / "fonte.csv"
    source_data.to_csv(path, encoding="utf-8-sig", index=False)
    result = read_source(path)
    assert_frame_equal(result, source_data)
    assert result["TLD"].eq("na").all()


@pytest.mark.parametrize(
    ("column", "bad_value", "message"),
    [("label", 2, "rótulos"), ("IsHTTPS", 2, "IsHTTPS"), ("URLCharProb", 1.5, "URLCharProb")],
)
def test_classes_e_dominios_invalidos(source_data, column, bad_value, message):
    source_data.loc[0, column] = bad_value
    with pytest.raises(ValueError, match=message):
        validate_schema(source_data)


def test_cabecalho_e_tipo_invalidos(source_data):
    with pytest.raises(ValueError, match="cabeçalho"):
        validate_schema(source_data.drop(columns="TLD"))
    wrong_type = source_data.astype({"IsHTTPS": "string"})
    with pytest.raises(ValueError, match="Tipos incompatíveis.*IsHTTPS"):
        validate_schema(wrong_type)


def test_csv_rejeita_linha_com_campo_extra(source_data, tmp_path):
    path = tmp_path / "fonte.csv"
    lines = source_data.to_csv(index=False).splitlines()
    lines[1] += ",campo-extra"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="tipos previstos"):
        read_source(path)


def test_identidade_e_dominio_sem_rede():
    main = parse_url("https://Sub.Example.co.uk:443")
    assert main.canonical == "https://sub.example.co.uk/"
    assert domain_key(main.host, main.is_ip) == ("example.co.uk", "psl_icann")
    private = parse_url("https://sub.exemplo.github.io/")
    assert domain_key(private.host, private.is_ip) == ("exemplo.github.io", "psl_privado")
    ip = parse_url("http://[2001:0db8::1]:80/")
    assert ip.canonical == "http://[2001:db8::1]/"
    assert domain_key(ip.host, ip.is_ip) == ("2001:db8::1", "ip")
    assert (
        parse_url("https://example.test/Caso").canonical
        != parse_url("https://example.test/caso").canonical
    )
    assert parse_url("https://example.test/p#parte").canonical.endswith("#parte")
    assert domain_key("sub.example.test", False) == ("example.test", "sufixo_desconhecido")


def test_consolidacao_conflitos_particoes_e_determinismo(source_data):
    duplicate = source_data.iloc[[0]].copy()
    equivalent = duplicate.copy()
    equivalent["URL"] = "https://EXAMPLE.com:443/pagina-0"
    conflict = source_data.iloc[[1]].copy()
    conflict[TARGET] = 0
    invalid = source_data.iloc[[2]].copy()
    invalid["URL"] = "sem esquema nem host"
    data = pd.concat([source_data, duplicate, equivalent, conflict, invalid], ignore_index=True)
    tables, quality = prepare_records(data)
    repeated, repeated_quality = prepare_records(data)

    assert quality == repeated_quality
    assert quality["raw"]["duplicate_rows_extra"] == 1
    assert quality["raw"]["duplicate_exact_urls_extra"] == 2
    assert quality["raw"]["conflicting_exact_url_groups"] == 1
    assert quality["audit"]["invalid_urls"] == 1
    assert quality["audit"]["canonical_url_conflict_rows"] == 2
    assert quality["stages"]["supervised_rows"] == 9
    assert quality["stages"]["unsupervised_rows"] == 10
    assert not any(quality["checks"].values())
    for name, frame in tables.items():
        assert_frame_equal(frame, repeated[name])
        assert frame[RECORD_ID].is_unique

    features = tables["atributos.parquet"]
    labels = tables["rotulos.parquet"]
    partitions = tables["particoes.parquet"]
    assert features[RECORD_ID].equals(labels[RECORD_ID])
    assert features[RECORD_ID].equals(partitions[RECORD_ID])
    assert {"URL", "Domain", "Title", "FILENAME", TARGET}.isdisjoint(features)
    assert partitions.groupby("domain_group")["split"].nunique().eq(1).all()
    assert all(set(split["classes"]) == {"0", "1"} for split in quality["splits"].values())

    unsupervised = tables["nao_supervisionado.parquet"]
    evaluation = tables["rotulos_nao_supervisionado.parquet"]
    assert unsupervised[RECORD_ID].equals(evaluation[RECORD_ID])
    assert list(unsupervised) == [RECORD_ID, *UNSUPERVISED]
    assert evaluation[TARGET].isna().sum() == 1
    relabeled = data.copy()
    relabeled.loc[relabeled.index[-2], TARGET] = 1
    assert_frame_equal(unsupervised, prepare_records(relabeled)[0]["nao_supervisionado.parquet"])


def test_preprocessador_sem_ajuste_e_categoria_nova(source_data):
    tables, _ = prepare_records(source_data)
    data = tables["atributos.parquet"].copy()
    fit = data.iloc[:-1].assign(url_tld="conhecido")
    later = data.iloc[[-1]].assign(url_tld="novo")
    fit["url_tld"] = fit["url_tld"].astype("string")
    fit.loc[fit.index[0], "url_tld"] = pd.NA
    assert set(SUPERVISED["com_similaridade"]) - set(SUPERVISED["sem_similaridade"]) == {SIMILARITY}
    first = build_preprocessor("sem_similaridade")
    second = build_preprocessor("com_similaridade")
    assert not hasattr(first, "transformers_")
    first.fit(fit)
    second.fit(fit)
    assert first.transform(later).shape[1] + 1 == second.transform(later).shape[1]
    assert "nominais__url_tld_novo" not in first.get_feature_names_out()


def test_ingestao_e_materializacao_idempotentes(sample_archive, tmp_path):
    raw = tmp_path / "raw"
    destination = tmp_path / "processed"
    manifest = ingestao.ingestao(raw, sample_archive)
    raw_times = {path.name: path.stat().st_mtime_ns for path in raw.iterdir()}
    assert manifest == ingestao.ingestao(raw, sample_archive)
    assert raw_times == {path.name: path.stat().st_mtime_ns for path in raw.iterdir()}
    assert (raw / ingestao.ZIP_NAME).read_bytes() == sample_archive.read_bytes()

    quality = preparacao(raw, destination)
    times = {path.name: path.stat().st_mtime_ns for path in destination.iterdir()}
    assert preparacao(raw, destination) == quality
    assert times == {path.name: path.stat().st_mtime_ns for path in destination.iterdir()}
    alternate = tmp_path / "other"
    assert preparacao(raw, alternate) == quality
    for path in destination.iterdir():
        assert (alternate / path.name).read_bytes() == path.read_bytes()


def test_zip_corrompido_nao_publica_e_snapshot_alterado_falha(sample_archive, tmp_path):
    bad = tmp_path / "corrompido.zip"
    bad.write_bytes(b"nao e um zip")
    raw = tmp_path / "raw"
    with pytest.raises(ValueError, match="SHA-256"):
        ingestao.ingestao(raw, bad)
    assert not raw.exists()
    ingestao.ingestao(raw, sample_archive)
    (raw / ingestao.CSV_NAME).write_bytes(b"alterado")
    with pytest.raises(ValueError, match="SHA-256"):
        ingestao.validate_snapshot(raw)


@pytest.mark.parametrize("name", ["atributos.parquet", "../arquivo-inesperado"])
def test_validacao_rejeita_contrato_com_lista_de_hashes_alterada(sample_archive, tmp_path, name):
    raw = tmp_path / "raw"
    destination = tmp_path / "processed"
    ingestao.ingestao(raw, sample_archive)
    preparacao(raw, destination)
    path = destination / "contrato.json"
    contract = json.loads(path.read_text(encoding="utf-8"))
    if name in contract["sha256"]:
        del contract["sha256"][name]
    else:
        contract["sha256"][name] = "0" * 64
    path.write_text(json.dumps(contract), encoding="utf-8")
    with pytest.raises(ValueError, match="hashes dos artefatos esperados"):
        preparacao(raw, destination)
