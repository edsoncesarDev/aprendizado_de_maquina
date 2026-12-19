"""Coleta única e leitura tipada do feed PhishTank `online-valid` (Parte 4).

O feed tem limite de requisições por cliente (75 a cada 3 dias em 19/12/2026). Por isso a
coleta faz **uma** requisição, guarda o arquivo com manifesto e SHA-256 e, nas reexecuções,
só valida o snapshot local. As URLs do feed são potencialmente maliciosas: o código as trata
como texto e nunca as acessa.

Uso, na raiz do repositório::

    uv run invoke phishtank
"""

import argparse
import bz2
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import pandas as pd

from src.data.ingestao import sha256_file

EXTERNAL_DIR = Path("data/external/phishtank")
REPORTS_DIR = Path("reports/temporal")
CSV_NAME = "online-valid.csv"
MANIFEST_NAME = "manifesto.json"
QUALITY_NAME = "qualidade_phishtank.json"
SOURCE = "https://data.phishtank.com/data/online-valid.csv"
DOCS = "https://phishtank.org/developer_info.php"
TERMS = "https://phishtank.org/terms.php"
USER_AGENT = "projeto-academico-phishing-ml/1.0 (estudo de aprendizado de maquina)"
COLUMNS = (
    "phish_id",
    "url",
    "phish_detail_url",
    "submission_time",
    "verified",
    "verification_time",
    "online",
    "target",
)
TIME_COLUMNS = ("submission_time", "verification_time")
UNKNOWN_TARGET = "Other"
RELEVANT_HEADERS = (
    "Content-Type",
    "Content-Length",
    "Last-Modified",
    "ETag",
    "Date",
    "X-Request-Limit",
    "X-Request-Limit-Interval",
    "X-Request-Count",
)


class _RecordingRedirect(HTTPRedirectHandler):
    """Guarda os cabeçalhos do redirecionamento, onde o serviço informa os limites."""

    def __init__(self) -> None:
        self.hops: list[dict] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.hops.append({"status": code, "headers": _relevant(headers)})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _relevant(headers) -> dict[str, str]:
    return {name: headers[name] for name in RELEVANT_HEADERS if headers.get(name) is not None}


def _without_query(url: str) -> str:
    """Remove a assinatura temporária da URL do CDN antes de registrá-la."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}{parts.path}"


def snapshots(base: Path = EXTERNAL_DIR) -> list[Path]:
    """Pastas de snapshot já publicadas, em ordem cronológica."""
    if not base.exists():
        return []
    return sorted(path.parent for path in base.glob(f"*/{MANIFEST_NAME}"))


def validate_snapshot(folder: Path) -> dict:
    """Confere tamanho e SHA-256 do CSV contra o manifesto do snapshot."""
    manifest = json.loads((folder / MANIFEST_NAME).read_text(encoding="utf-8"))
    path = folder / CSV_NAME
    expected = manifest["file"]
    if path.stat().st_size != expected["bytes"] or sha256_file(path) != expected["sha256"]:
        raise ValueError(f"Snapshot {folder.name} difere do manifesto.")
    return manifest


def _download(target: Path, timeout: int = 180) -> dict:
    """Faz a única requisição da coleta. Não há nova tentativa em caso de falha."""
    recorder = _RecordingRedirect()
    opener = build_opener(recorder)
    request = Request(SOURCE, headers={"User-Agent": USER_AGENT, "Accept": "text/csv"})
    started = datetime.now(UTC)
    try:
        with opener.open(request, timeout=timeout) as response, target.open("wb") as stream:
            status = response.status
            final_url = response.geturl()
            headers = _relevant(response.headers)
            shutil.copyfileobj(response, stream)
    except HTTPError as error:
        details = {
            "status": error.code,
            "headers": _relevant(error.headers),
            "redirects": recorder.hops,
        }
        raise RuntimeError(f"Coleta recusada, sem nova tentativa: {details}") from None
    # O arquivo é guardado mesmo com cabeçalho inesperado: não há segunda requisição.
    return {
        "mode": "download",
        "requested_at_utc": started.isoformat(timespec="seconds"),
        "status": status,
        "final_url": _without_query(final_url),
        "redirects": recorder.hops,
        "headers": headers,
        "csv_header_ok": _header_ok(target),
    }


def _header_ok(path: Path) -> bool:
    with path.open("r", encoding="utf-8-sig", errors="replace") as stream:
        return tuple(stream.readline().strip().split(",")) == COLUMNS


def _import(source: Path, target: Path) -> dict:
    """Copia um arquivo oficial já baixado (CSV ou CSV.BZ2), sem acessar a rede."""
    if source.suffix == ".bz2":
        with bz2.open(source, "rb") as stream, target.open("wb") as output:
            shutil.copyfileobj(stream, output)
    else:
        shutil.copyfile(source, target)
    if not _header_ok(target):
        raise ValueError("O arquivo indicado não tem o cabeçalho CSV documentado do feed.")
    return {
        "mode": "cópia local obtida pelo usuário no endereço oficial",
        "requested_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "original_name": source.name,
        "original_modified_utc": datetime.fromtimestamp(source.stat().st_mtime, UTC).isoformat(
            timespec="seconds"
        ),
        "original_sha256": sha256_file(source),
        "headers": {},
        "csv_header_ok": True,
    }


def coletar(
    base: Path = EXTERNAL_DIR, novo: bool = False, arquivo: Path | None = None
) -> tuple[Path, dict]:
    """Valida o snapshot mais recente; sem snapshot (ou com ``novo``), baixa ou importa um."""
    existing = snapshots(base)
    if existing and not novo:
        return existing[-1], validate_snapshot(existing[-1])

    folder = base / datetime.now(UTC).date().isoformat()
    if folder.exists():
        raise FileExistsError(f"Já existe um snapshot em {folder}; não baixo de novo no dia.")
    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=base) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        csv_path = stage / CSV_NAME
        request = _download(csv_path) if arquivo is None else _import(arquivo, csv_path)
        manifest = {
            "dataset": "PhishTank online-valid",
            "operator": "Cisco Talos Intelligence Group",
            "source": SOURCE,
            "documentation": DOCS,
            "terms": TERMS,
            "user_agent": USER_AGENT if arquivo is None else None,
            "request": request,
            "file": {
                "name": CSV_NAME,
                "bytes": csv_path.stat().st_size,
                "sha256": sha256_file(csv_path),
            },
            "timezone": "UTC",
            "notes": (
                "Uma requisição; URLs tratadas apenas como texto local."
                if arquivo is None
                else "Cópia importada sem acesso à rede; URLs tratadas apenas como texto local."
            ),
        }
        (stage / MANIFEST_NAME).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(folder)
    return folder, manifest


def read_feed(path: Path) -> pd.DataFrame:
    """Lê o CSV como texto e converte os tipos: ID inteiro e horários em UTC."""
    data = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if tuple(data.columns) != COLUMNS:
        raise ValueError("Colunas do feed diferentes das documentadas.")
    data["phish_id"] = pd.to_numeric(data["phish_id"], errors="coerce").astype("Int64")
    for name in TIME_COLUMNS:
        data[name] = pd.to_datetime(data[name], errors="coerce", utc=True, format="ISO8601")
    for name in ("url", "phish_detail_url", "verified", "online", "target"):
        data[name] = data[name].astype("string").str.strip().replace("", pd.NA)
    return data


def quality_report(data: pd.DataFrame) -> dict:
    """Resumo agregado de qualidade e cobertura; não contém URLs."""
    target = data["target"]
    informed = target.notna() & target.ne(UNKNOWN_TARGET)
    submission = data["submission_time"].dropna()
    verification = data["verification_time"].dropna()
    return {
        "rows": len(data),
        "distinct_phish_id": int(data["phish_id"].nunique()),
        "duplicate_phish_id_extra": int(data["phish_id"].dropna().duplicated().sum()),
        "duplicate_url_extra": int(data["url"].dropna().duplicated().sum()),
        "missing": {name: int(data[name].isna().sum()) for name in COLUMNS},
        "submission_time": {
            "min": submission.min().isoformat() if len(submission) else None,
            "max": submission.max().isoformat() if len(submission) else None,
        },
        "verification_time": {
            "min": verification.min().isoformat() if len(verification) else None,
            "max": verification.max().isoformat() if len(verification) else None,
        },
        "verified_values": {str(k): int(v) for k, v in data["verified"].value_counts().items()},
        "online_values": {str(k): int(v) for k, v in data["online"].value_counts().items()},
        "target_informed": int(informed.sum()),
        "target_informed_fraction": float(informed.mean()) if len(data) else 0.0,
        "target_other": int(target.eq(UNKNOWN_TARGET).sum()),
        "target_missing": int(target.isna().sum()),
        "distinct_targets": int(target[informed].nunique()),
        "verification_before_submission": int(
            (data["verification_time"] < data["submission_time"]).sum()
        ),
    }


def write_quality(report: dict, manifest: dict, destination: Path = REPORTS_DIR) -> Path:
    """Grava o relatório agregado (versionável) com a procedência do snapshot."""
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / QUALITY_NAME
    payload = {
        "snapshot": {
            "requested_at_utc": manifest["request"]["requested_at_utc"],
            "sha256": manifest["file"]["sha256"],
            "bytes": manifest["file"]["bytes"],
            "mode": manifest["request"]["mode"],
            "last_modified": manifest["request"]["headers"].get("Last-Modified"),
            "source": manifest["source"],
        },
        **report,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--novo", action="store_true", help="baixa outro snapshot mesmo havendo um anterior"
    )
    parser.add_argument(
        "--arquivo", type=Path, help="cópia local do online-valid.csv (ou .csv.bz2) oficial"
    )
    args = parser.parse_args()
    folder, manifest = coletar(novo=args.novo, arquivo=args.arquivo)
    report = quality_report(read_feed(folder / CSV_NAME))
    path = write_quality(report, manifest)
    print(
        f"Snapshot {folder} validado (SHA-256 {manifest['file']['sha256'][:12]}…, "
        f"{report['rows']} linhas). Qualidade em {path}."
    )


if __name__ == "__main__":
    main()
