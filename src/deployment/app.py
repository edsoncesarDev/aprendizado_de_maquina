from pathlib import Path
import joblib
import pandas as pd

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
CAMINHO_MODELO = RAIZ_PROJETO / "models" / "classificador_phishing.joblib"


def carregar_artefato():
    if not CAMINHO_MODELO.exists():
        raise FileNotFoundError(
            f"Modelo não encontrado em {CAMINHO_MODELO}. Execute 'uv run python -m src.model.treinamento' primeiro."
        )
    return joblib.load(CAMINHO_MODELO)


def prever_url(atributos: dict) -> dict:
    artefato = carregar_artefato()
    modelo = artefato["modelo"]
    colunas = artefato["colunas"]

    df_entrada = pd.DataFrame([atributos]).reindex(columns=colunas, fill_value=0.0)
    predicao = int(modelo.predict(df_entrada)[0])
    prob_phishing = float(modelo.predict_proba(df_entrada)[0][1])

    return {
        "modelo_utilizado": artefato["nome_modelo"],
        "classe_predita": "Phishing" if predicao == 1 else "Legítimo",
        "probabilidade_phishing": round(prob_phishing, 4),
    }


if __name__ == "__main__":
    exemplo_suspeito = {
        "URLLength": 85,
        "DomainLength": 32,
        "IsDomainIP": 0,
        "URLSimilarityIndex": 18.5,
        "NoOfSubDomain": 3,
        "nivel_subdominio_ord": 2,
        "IsHTTPS": 0,
        "HasFavicon": 0,
    }
    print(prever_url(exemplo_suspeito))