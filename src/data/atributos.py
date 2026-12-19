"""Atributos de URL disponíveis pelo texto e fábrica de pré-processamento."""

from dataclasses import dataclass
from functools import lru_cache
from ipaddress import ip_address
from urllib.parse import SplitResult, urlsplit, urlunsplit

import pandas as pd
import tldextract
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

UNSUPERVISED = (
    "url_chars",
    "url_host_chars",
    "url_path_chars",
    "url_query_chars",
    "url_digits",
    "url_letters",
    "url_percent_signs",
    "url_equal_signs",
    "url_ampersands",
    "url_host_is_ip",
)
CATEGORICAL = ("url_tld",)
SIMILARITY = "URLSimilarityIndex"
SUPERVISED = {
    "sem_similaridade": (*UNSUPERVISED, "url_scheme_is_https", *CATEGORICAL),
    "com_similaridade": (*UNSUPERVISED, "url_scheme_is_https", *CATEGORICAL, SIMILARITY),
}
LEXICAL = SUPERVISED["sem_similaridade"]

# A lista embarcada no pacote fixado cobre sufixos públicos e privados sem rede ou cache.
PSL = tldextract.TLDExtract(cache_dir=None, suffix_list_urls=(), include_psl_private_domains=True)


@dataclass(frozen=True)
class ParsedURL:
    text: str
    parts: SplitResult
    host: str
    canonical: str
    is_ip: bool


def parse_url(value: str) -> ParsedURL:
    """Normaliza só a autoridade e elementos sintáticos conservadores, localmente."""
    text = value.strip()
    parts = urlsplit(text)
    if parts.scheme not in {"http", "https"} or parts.hostname is None:
        raise ValueError("URL HTTP/HTTPS sem host analisável.")
    host = parts.hostname.removesuffix(".").encode("idna").decode("ascii").lower()
    try:
        host = ip_address(host).compressed
        is_ip = True
    except ValueError:
        is_ip = False
        for label in host.split("."):
            if (
                len(label) > 63
                or not label.replace("-", "").isalnum()
                or label.startswith("-")
                or label.endswith("-")
            ):
                raise ValueError("Host sem a estrutura de IP ou nome DNS.") from None

    userinfo, separator, _ = parts.netloc.rpartition("@")
    authority = f"{userinfo}@" if separator else ""
    authority += f"[{host}]" if ":" in host else host
    default_port = 443 if parts.scheme == "https" else 80
    if parts.port not in {None, default_port}:
        authority += f":{parts.port}"
    canonical = urlunsplit(parts._replace(netloc=authority, path=parts.path or "/"))
    return ParsedURL(text, parts, host, canonical, is_ip)


@lru_cache(maxsize=16_384)
def domain_key(host: str, is_ip: bool) -> tuple[str, str]:
    """Retorna domínio registrável ou fallback, junto com seu tipo de resolução."""
    if is_ip:
        return host, "ip"
    match = PSL(host)
    if match.top_domain_under_public_suffix:
        kind = "psl_privado" if match.is_private else "psl_icann"
        return match.top_domain_under_public_suffix, kind
    if "." in host and not match.suffix:
        return ".".join(host.rsplit(".", maxsplit=2)[-2:]), "sufixo_desconhecido"
    return host, "host_completo"


def lexical_features(url: ParsedURL) -> dict[str, int | str | None]:
    """Calcula propriedades de uma única URL, sem consultar tabelas de rótulos."""
    text = url.text
    return {
        "url_chars": len(text),
        "url_host_chars": len(url.host),
        "url_path_chars": len(url.parts.path),
        "url_query_chars": len(url.parts.query),
        "url_digits": sum(char.isdigit() for char in text),
        "url_letters": sum(char.isalpha() for char in text),
        "url_percent_signs": text.count("%"),
        "url_equal_signs": text.count("="),
        "url_ampersands": text.count("&"),
        "url_host_is_ip": int(url.is_ip),
        "url_scheme_is_https": int(url.parts.scheme == "https"),
        "url_tld": url.host.rsplit(".", maxsplit=1)[-1]
        if "." in url.host and not url.is_ip
        else None,
    }


def build_preprocessor(profile: str = "sem_similaridade") -> ColumnTransformer:
    """Cria um transformador ainda não ajustado para treino e validação cruzada."""
    features = SUPERVISED[profile]
    numerical = [name for name in features if name not in CATEGORICAL]
    return ColumnTransformer(
        [
            (
                "numericas",
                make_pipeline(
                    SimpleImputer(strategy="median", keep_empty_features=True),
                    StandardScaler(),
                ),
                numerical,
            ),
            (
                "nominais",
                make_pipeline(
                    SimpleImputer(
                        missing_values=pd.NA,
                        strategy="constant",
                        fill_value="__ausente__",
                        keep_empty_features=True,
                    ),
                    OneHotEncoder(handle_unknown="ignore"),
                ),
                list(CATEGORICAL),
            ),
        ]
    )
