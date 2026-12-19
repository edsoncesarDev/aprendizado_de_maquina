"""Ingestão imutável do snapshot acadêmico PhiUSIIL (UCI 967)."""

import argparse
import json
import shutil
from datetime import UTC, datetime
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

RAW_DIR = Path("data/raw/phiusiil")
CSV_NAME = "PhiUSIIL_Phishing_URL_Dataset.csv"
ZIP_NAME = "phiusiil.zip"
MANIFEST_NAME = "manifesto.json"
SOURCE = "https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset"
DOWNLOAD = "https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip"
CHECKSUMS = {
    ZIP_NAME: "0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a",
    CSV_NAME: "a236549cd369cd80bd478ff8e1779cbf44c58d5c3f79f7a51a1adbed7d06d1c6",
}


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def check_file(path: Path, expected: str) -> None:
    if sha256_file(path) != expected:
        raise ValueError(f"SHA-256 inválido para {path.name}.")


def validate_snapshot(raw_dir: Path = RAW_DIR) -> dict:
    """Valida os arquivos publicados antes de qualquer leitura para preparo."""
    manifest = json.loads((raw_dir / MANIFEST_NAME).read_text(encoding="utf-8"))
    if manifest["snapshot"] != CHECKSUMS[ZIP_NAME]:
        raise ValueError("Manifesto de origem diferente do snapshot fixado.")
    for name, expected in CHECKSUMS.items():
        path = raw_dir / name
        check_file(path, expected)
        if manifest["files"][name] != {"sha256": expected, "bytes": path.stat().st_size}:
            raise ValueError(f"Manifesto de origem inconsistente para {name}.")
    return manifest


def ingestao(raw_dir: Path = RAW_DIR, archive: Path | None = None) -> dict:
    """Baixa o ZIP oficial ou valida uma cópia já obtida e publica o snapshot uma vez."""
    if raw_dir.exists():
        if archive is not None:
            check_file(archive, CHECKSUMS[ZIP_NAME])
        return validate_snapshot(raw_dir)

    raw_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=raw_dir.parent) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        zip_path = stage / ZIP_NAME
        if archive is None:
            request = Request(DOWNLOAD, headers={"User-Agent": "Projeto-academico-PhiUSIIL/1"})
            with urlopen(request, timeout=120) as response, zip_path.open("wb") as target:
                shutil.copyfileobj(response, target)
        else:
            shutil.copyfile(archive, zip_path)
        check_file(zip_path, CHECKSUMS[ZIP_NAME])

        csv_path = stage / CSV_NAME
        with ZipFile(zip_path) as compressed:
            if compressed.namelist() != [CSV_NAME]:
                raise ValueError("O ZIP da UCI não contém somente o CSV esperado.")
            with compressed.open(CSV_NAME) as source, csv_path.open("wb") as target:
                shutil.copyfileobj(source, target)
        check_file(csv_path, CHECKSUMS[CSV_NAME])

        manifest = {
            "dataset": "PhiUSIIL Phishing URL (Website)",
            "uci_id": 967,
            "source": SOURCE,
            "download_url": DOWNLOAD,
            "authors": ["Arvind Prasad", "Shalini Chandra"],
            "license": "CC BY 4.0",
            "doi": "10.1016/j.cose.2023.103545",
            "snapshot": CHECKSUMS[ZIP_NAME],
            "published": "2024-03-03",
            "obtained_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "format": "ZIP com CSV separado por vírgulas, UTF-8 com BOM",
            "files": {
                name: {"sha256": expected, "bytes": (stage / name).stat().st_size}
                for name, expected in CHECKSUMS.items()
            },
        }
        (stage / MANIFEST_NAME).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        try:
            stage.rename(raw_dir)
        except OSError:
            if not raw_dir.exists():
                raise
            # Outra execução pode ter publicado o mesmo snapshot durante o download.
            return validate_snapshot(raw_dir)

    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivo", type=Path, help="cópia local do ZIP oficial")
    args = parser.parse_args()
    manifest = ingestao(archive=args.arquivo)
    print(f"UCI 967 validado em {RAW_DIR} (SHA-256 {manifest['snapshot']}).")


if __name__ == "__main__":
    main()
