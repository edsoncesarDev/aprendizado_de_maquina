"""Tipos e domínios de valores do CSV PhiUSIIL publicado pela UCI."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

IDENTIFIERS = ("FILENAME", "URL", "Domain", "Title")
TARGET = "label"
RECORD_ID = "record_id"
SOURCE_COLUMNS = tuple(
    """FILENAME URL URLLength Domain DomainLength IsDomainIP TLD URLSimilarityIndex
    CharContinuationRate TLDLegitimateProb URLCharProb TLDLength NoOfSubDomain HasObfuscation
    NoOfObfuscatedChar ObfuscationRatio NoOfLettersInURL LetterRatioInURL NoOfDegitsInURL
    DegitRatioInURL NoOfEqualsInURL NoOfQMarkInURL NoOfAmpersandInURL NoOfOtherSpecialCharsInURL
    SpacialCharRatioInURL IsHTTPS LineOfCode LargestLineLength HasTitle Title DomainTitleMatchScore
    URLTitleMatchScore HasFavicon Robots IsResponsive NoOfURLRedirect NoOfSelfRedirect
    HasDescription NoOfPopup NoOfiFrame HasExternalFormSubmit HasSocialNet HasSubmitButton
    HasHiddenFields HasPasswordField Bank Pay Crypto HasCopyrightInfo NoOfImage NoOfCSS NoOfJS
    NoOfSelfRef NoOfEmptyRef NoOfExternalRef label""".split()
)
TEXT = (*IDENTIFIERS, "TLD")
FRACTIONS = (
    "CharContinuationRate",
    "TLDLegitimateProb",
    "URLCharProb",
    "ObfuscationRatio",
    "LetterRatioInURL",
    "DegitRatioInURL",
    "SpacialCharRatioInURL",
)
SCORES = ("URLSimilarityIndex", "DomainTitleMatchScore", "URLTitleMatchScore")
BINARY = tuple(
    """IsDomainIP HasObfuscation IsHTTPS HasTitle HasFavicon Robots IsResponsive HasDescription
    HasExternalFormSubmit HasSocialNet HasSubmitButton HasHiddenFields HasPasswordField Bank Pay
    Crypto HasCopyrightInfo label""".split()
)
NUMERIC = tuple(column for column in SOURCE_COLUMNS if column not in TEXT)
SOURCE_FEATURES = tuple(column for column in SOURCE_COLUMNS if column not in (*IDENTIFIERS, TARGET))
DTYPES = {column: "Int64" for column in NUMERIC} | dict.fromkeys(TEXT, "string")
DTYPES.update(dict.fromkeys((*FRACTIONS, *SCORES), "Float64"))


def validate_schema(data: pd.DataFrame) -> None:
    """Rejeita esquema, tipos e valores fora do contrato, sem expor linhas do CSV."""
    if tuple(data.columns) != SOURCE_COLUMNS or data.empty:
        raise ValueError("O cabeçalho e a quantidade de registros devem seguir o esquema UCI 967.")
    wrong_types = [column for column in data if str(data[column].dtype) != DTYPES[column]]
    if wrong_types:
        raise ValueError(f"Tipos incompatíveis no esquema: {', '.join(wrong_types)}.")
    if data[TARGET].isna().any() or set(data[TARGET].unique()) != {0, 1}:
        raise ValueError("O alvo deve conter somente os rótulos 0 e 1, ambos presentes.")

    for column in NUMERIC:
        values = data[column].dropna()
        upper = 1 if column in (*FRACTIONS, *BINARY) else 100 if column in SCORES else np.inf
        if not np.isfinite(values).all() or not values.between(0, upper).all():
            raise ValueError(f"Valor fora do domínio permitido na coluna {column}.")


def read_source(path: Path) -> pd.DataFrame:
    """Lê o CSV preservando textos como 'na' e tipando ausências físicas."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", pd.errors.ParserWarning)
        try:
            data = pd.read_csv(
                path,
                encoding="utf-8-sig",
                keep_default_na=False,
                na_values=[""],
                dtype=DTYPES,
                index_col=False,
                on_bad_lines="error",
            )
        except (ValueError, TypeError, pd.errors.ParserWarning):
            raise ValueError("O CSV não pôde ser interpretado com os tipos previstos.") from None
    validate_schema(data)
    return data
