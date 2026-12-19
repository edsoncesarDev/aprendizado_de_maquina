"""Consolida URLs e materializa o contrato de dados das próximas etapas."""

import argparse
import json
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from src.data.atributos import (
    LEXICAL,
    SUPERVISED,
    UNSUPERVISED,
    domain_key,
    lexical_features,
    parse_url,
)
from src.data.esquema import IDENTIFIERS, NUMERIC, RECORD_ID, SOURCE_FEATURES, TARGET, read_source
from src.data.ingestao import CSV_NAME, RAW_DIR, check_file, sha256_file, validate_snapshot

PROCESSED_DIR = Path("data/processed/phiusiil")
CONTRACT_NAME = "contrato.json"
QUALITY_NAME = "qualidade.json"
ARTIFACT_NAMES = (
    "atributos.parquet",
    "identificadores.parquet",
    "rotulos.parquet",
    "particoes.parquet",
    "nao_supervisionado.parquet",
    "rotulos_nao_supervisionado.parquet",
    QUALITY_NAME,
)
SCHEMA_VERSION = 1
SEED = 42
TEST_FRACTION = 0.2


def _key(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


def _counts(values: pd.Series) -> dict[str, int]:
    return {str(value): int(count) for value, count in values.value_counts().sort_index().items()}


def _raw_profile(data: pd.DataFrame) -> dict:
    column_profile = {}
    for name, values in data.items():
        profile = {
            "dtype": str(values.dtype),
            "missing": int(values.isna().sum()),
            "distinct": int(values.nunique()),
        }
        if name in NUMERIC and values.notna().any():
            profile.update(min=values.min().item(), max=values.max().item())
        column_profile[name] = profile
    labeled_urls = data.groupby("URL")[TARGET].nunique()
    return {
        "rows": len(data),
        "columns": len(data.columns),
        "classes": _counts(data[TARGET]),
        "columns_profile": column_profile,
        "missing_cells": sum(profile["missing"] for profile in column_profile.values()),
        "duplicate_rows_extra": int(data.duplicated().sum()),
        "duplicate_exact_urls_extra": int(data["URL"].dropna().duplicated().sum()),
        "conflicting_exact_url_groups": int(labeled_urls.gt(1).sum()),
        "literal_na_in_tld": int(data["TLD"].eq("na").sum()),
        "literal_na_in_title": int(data["Title"].eq("na").sum()),
    }


def _describe_urls(values: pd.Series) -> pd.DataFrame:
    rows = []
    for value in values:
        try:
            url = parse_url(value) if pd.notna(value) else None
        except ValueError:
            url = None
        if url is None:
            rows.append({})
            continue
        group, method = domain_key(url.host, url.is_ip)
        rows.append(
            {
                RECORD_ID: _key(url.canonical),
                "domain_group": _key(group),
                "group_method": method,
                "parsed_host": url.host,
                **lexical_features(url),
            }
        )
    columns = [RECORD_ID, "domain_group", "group_method", "parsed_host", *LEXICAL]
    return pd.DataFrame(rows, index=values.index, columns=columns).astype(
        {name: "Int64" for name in LEXICAL if name != "url_tld"} | {"url_tld": "string"}
    )


def _partition(records: pd.DataFrame, seed: int) -> tuple[pd.DataFrame, dict, dict]:
    groups = records["domain_group"]
    splitter = GroupShuffleSplit(n_splits=1, test_size=TEST_FRACTION, random_state=seed)
    train, test = next(splitter.split(records, groups=groups))
    partitions = records[[RECORD_ID, "domain_group"]].copy()
    partitions["split"] = "train"
    partitions.loc[records.index[test], "split"] = "test"
    summary = {}
    for name, positions in [("train", train), ("test", test)]:
        subset = records.iloc[positions]
        classes = _counts(subset[TARGET])
        if set(classes) != {"0", "1"}:
            raise ValueError("A divisão por domínio deve conter as duas classes em cada partição.")
        summary[name] = {
            "rows": len(subset),
            "groups": subset["domain_group"].nunique(),
            "classes": classes,
        }

    checks = {
        "domain_group_overlap": len(set(groups.iloc[train]) & set(groups.iloc[test])),
        "record_id_overlap": len(
            set(records[RECORD_ID].iloc[train]) & set(records[RECORD_ID].iloc[test])
        ),
        "exact_url_overlap": len(set(records["URL"].iloc[train]) & set(records["URL"].iloc[test])),
    }
    if any(checks.values()) or len(train) + len(test) != len(records):
        raise ValueError("A partição apresentou sobreposição ou omissão de registros.")
    return partitions, summary, checks


def prepare_records(data: pd.DataFrame, seed: int = SEED) -> tuple[dict[str, pd.DataFrame], dict]:
    """Prepara um DataFrame validado por read_source e mantém os atributos de origem intactos."""
    quality = {"raw": _raw_profile(data)}
    described = _describe_urls(data["URL"])
    valid = described[RECORD_ID].notna()
    parsed = pd.concat([described.loc[valid], data.loc[valid]], axis="columns")
    if parsed.empty:
        raise ValueError("Nenhuma URL da origem pôde ser interpretada.")

    classes_per_id = parsed.groupby(RECORD_ID)[TARGET].transform("nunique")
    conflict = classes_per_id.gt(1)
    consistent = parsed.loc[~conflict]
    # A escolha da primeira ocorrência para esta matriz independe do rótulo.
    unlabeled = parsed.drop_duplicates(RECORD_ID).sort_values(RECORD_ID)
    supervised = consistent.drop_duplicates(RECORD_ID).sort_values(RECORD_ID)
    partitions, split_summary, checks = _partition(supervised, seed)

    unsupervised_labels = unlabeled[[RECORD_ID, TARGET]].copy()
    unsupervised_labels.loc[conflict.loc[unlabeled.index], TARGET] = pd.NA
    tables = {
        "atributos.parquet": supervised[[RECORD_ID, *SOURCE_FEATURES, *LEXICAL]],
        "identificadores.parquet": unlabeled[[RECORD_ID, *IDENTIFIERS]],
        "rotulos.parquet": supervised[[RECORD_ID, TARGET]],
        "particoes.parquet": partitions,
        "nao_supervisionado.parquet": unlabeled[[RECORD_ID, *UNSUPERVISED]],
        "rotulos_nao_supervisionado.parquet": unsupervised_labels,
    }
    quality.update(
        {
            "audit": {
                "invalid_urls": int((~valid).sum()),
                "canonical_url_conflict_groups": int(parsed.loc[conflict, RECORD_ID].nunique()),
                "canonical_url_conflict_rows": int(conflict.sum()),
                "mixed_label_domain_groups": int(
                    supervised.groupby("domain_group")[TARGET].nunique().gt(1).sum()
                ),
                "group_methods": _counts(supervised["group_method"]),
                "source_feature_disagreements": {
                    "URLLength_vs_literal_length": int(
                        parsed["URLLength"].ne(parsed["url_chars"]).sum()
                    ),
                    "Domain_vs_parsed_host": int(
                        parsed["Domain"].str.lower().ne(parsed["parsed_host"]).sum()
                    ),
                    "DomainLength_vs_literal_length": int(
                        parsed["DomainLength"].ne(parsed["Domain"].str.len()).sum()
                    ),
                    "IsHTTPS_vs_url_scheme": int(
                        parsed["IsHTTPS"].ne(parsed["url_scheme_is_https"]).sum()
                    ),
                    "IsDomainIP_vs_parsed_ip": int(
                        parsed["IsDomainIP"].ne(parsed["url_host_is_ip"]).sum()
                    ),
                },
            },
            "stages": {
                "input_rows": len(data),
                "parseable_url_rows": len(parsed),
                "supervised_after_conflicts_rows": len(consistent),
                "supervised_rows": len(supervised),
                "supervised_duplicate_urls_removed": len(consistent) - len(supervised),
                "supervised_classes": _counts(supervised[TARGET]),
                "unsupervised_rows": len(unlabeled),
                "unsupervised_duplicate_urls_removed": len(parsed) - len(unlabeled),
                "unsupervised_unresolved_labels": int(unsupervised_labels[TARGET].isna().sum()),
            },
            "splits": split_summary,
            "test_row_fraction": split_summary["test"]["rows"] / len(supervised),
            "checks": checks,
        }
    )
    return tables, quality


def _read_prepared(destination: Path, context: dict) -> dict:
    contract = json.loads((destination / CONTRACT_NAME).read_text(encoding="utf-8"))
    if contract["generation"] != context:
        raise ValueError("O destino tem outro contrato. Indique um novo diretório com --destino.")
    checksums = contract.get("sha256")
    if not isinstance(checksums, dict) or checksums.keys() != set(ARTIFACT_NAMES):
        raise ValueError("O contrato não lista exatamente os hashes dos artefatos esperados.")
    for name in ARTIFACT_NAMES:
        check_file(destination / name, checksums[name])
    return json.loads((destination / QUALITY_NAME).read_text(encoding="utf-8"))


def _write_json(path: Path, values: dict) -> None:
    path.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preparacao(
    raw_dir: Path = RAW_DIR, destination: Path = PROCESSED_DIR, seed: int = SEED
) -> dict:
    """Valida o snapshot e publica, de modo atômico, as relações e o relatório de qualidade."""
    snapshot = validate_snapshot(raw_dir)
    context = {
        "schema_version": SCHEMA_VERSION,
        "snapshot": snapshot["snapshot"],
        "seed": seed,
        "test_group_fraction": TEST_FRACTION,
        "tldextract": version("tldextract"),
        "scikit-learn": version("scikit-learn"),
    }
    if destination.exists():
        return _read_prepared(destination, context)

    tables, quality = prepare_records(read_source(raw_dir / CSV_NAME), seed)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "prepared"
        stage.mkdir()
        for name, frame in tables.items():
            frame.to_parquet(stage / name, engine="pyarrow", index=False)
        _write_json(stage / QUALITY_NAME, quality)
        contract = {
            "generation": context,
            "record_key": RECORD_ID,
            "target": TARGET,
            "labels": {"0": "phishing", "1": "legítimo"},
            "supervised_profiles": SUPERVISED,
            "unsupervised_features": UNSUPERVISED,
            "columns": {name: frame.columns.tolist() for name, frame in tables.items()},
            "sha256": {name: sha256_file(stage / name) for name in ARTIFACT_NAMES},
        }
        _write_json(stage / CONTRACT_NAME, contract)
        try:
            stage.rename(destination)
        except OSError:
            if not destination.exists():
                raise
            return _read_prepared(destination, context)
    return quality


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", type=Path, default=PROCESSED_DIR)
    args = parser.parse_args()
    quality = preparacao(destination=args.destino)
    print(f"Dados validados em {args.destino}.")
    for name, profile in quality["splits"].items():
        print(
            f"{name}: {profile['rows']} registros, {profile['groups']} grupos, {profile['classes']}"
        )


if __name__ == "__main__":
    main()
