import time
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

try:
    from xgboost import XGBClassifier

    TEM_XGBOOST = True
except ImportError:
    TEM_XGBOOST = False


RAIZ_PROJETO = Path(__file__).resolve().parents[2]
DIR_PROCESSED = RAIZ_PROJETO / "data" / "processed" / "phiusiil"
DIR_MODELS = RAIZ_PROJETO / "models"
DIR_REPORTS = RAIZ_PROJETO / "reports"
DIR_FIGURES = DIR_REPORTS / "figures"


def carregar_treino_teste() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Carrega atributos, rótulos e partições gerados pela Parte 1 em data/processed/phiusiil."""
    arq_atributos = DIR_PROCESSED / "atributos.parquet"
    arq_rotulos = DIR_PROCESSED / "rotulos.parquet"
    arq_particoes = DIR_PROCESSED / "particoes.parquet"

    for arq in (arq_atributos, arq_rotulos, arq_particoes):
        if not arq.exists():
            raise FileNotFoundError(
                f"Arquivo obrigatório não encontrado: {arq}. "
                "Execute 'uv run python -m src.data.preparacao' primeiro."
            )

    X_completo = pd.read_parquet(arq_atributos)
    df_rotulos = pd.read_parquet(arq_rotulos)
    df_particoes = pd.read_parquet(arq_particoes)

    col_alvo = next(
        (
            c
            for c in ["phishing", "target", "alvo", "label", "Label", "classe", "y"]
            if c in df_rotulos.columns
        ),
        df_rotulos.columns[0],
    )
    y_completo = pd.Series(df_rotulos[col_alvo].to_numpy(dtype=np.int64), name="phishing")

    col_part = next(
        (
            c
            for c in ["particao", "split", "conjunto", "subset", "is_test"]
            if c in df_particoes.columns
        ),
        df_particoes.columns[0],
    )
    serie_part = df_particoes[col_part].astype(str).str.lower().str.strip()

    if serie_part.isin(["train", "treino"]).any():
        mask_train = serie_part.isin(["train", "treino"]).to_numpy()
        mask_test = serie_part.isin(["test", "teste"]).to_numpy()
    else:
        mask_train = serie_part.isin(["0", "false"]).to_numpy()
        mask_test = serie_part.isin(["1", "true"]).to_numpy()

    X_train = X_completo.loc[mask_train].reset_index(drop=True)
    X_test = X_completo.loc[mask_test].reset_index(drop=True)
    y_train = y_completo.loc[mask_train].reset_index(drop=True)
    y_test = y_completo.loc[mask_test].reset_index(drop=True)

    print(f"Dados carregados de {DIR_PROCESSED.relative_to(RAIZ_PROJETO)}:")
    print(f"  Treino: {len(X_train)} registros | Teste: {len(X_test)} registros")
    return X_train, X_test, y_train, y_test


def preparar_matrizes(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
):
    """Padroniza alvo (1=phishing), remove colunas de alta cardinalidade e cria variável ordinal."""
    X_train = X_train.copy()
    X_test = X_test.copy()

    # Na base PhiUSIIL original, 1 = legítimo (~57%) e 0 = phishing (~43%).
    # Invertemos para o padrão de segurança: 1 = phishing, 0 = legítimo.
    if y_train.mean() > 0.5:
        print("Invertendo rótulo original do PhiUSIIL para padrão: 1 = phishing, 0 = legítimo.")
        y_train = 1 - y_train
        y_test = 1 - y_test

    # Cria variável ordinal por regra de negócio (faixas de subdomínios) se ainda não existir
    for df_parte in (X_train, X_test):
        if "NoOfSubDomain" in df_parte.columns and "nivel_subdominio_ord" not in df_parte.columns:
            df_parte["nivel_subdominio_ord"] = pd.cut(
                df_parte["NoOfSubDomain"].astype(float),
                bins=[-1, 0, 1, np.inf],
                labels=[0, 1, 2],  # 0: sem subdomínio < 1: normal < 2: suspeito
            ).astype(np.float64)

    colunas_remover = {"label", "Label", "FILENAME", "URL", "Domain", "Title", "TLD"}
    X_train = X_train.drop(columns=[c for c in colunas_remover if c in X_train.columns])
    X_test = X_test.drop(columns=[c for c in colunas_remover if c in X_test.columns])

    # Converte booleanos e tipos anuláveis do PyArrow para float64 puro do NumPy
    for col in X_train.columns:
        if pd.api.types.is_bool_dtype(X_train[col]):
            X_train[col] = X_train[col].astype(np.float64)
            if col in X_test.columns:
                X_test[col] = X_test[col].astype(np.float64)

    X_train = X_train.select_dtypes(include=[np.number]).astype(np.float64)
    X_test = X_test.reindex(columns=X_train.columns, fill_value=0.0).astype(np.float64)

    X_train = X_train.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    X_test = X_test.replace([np.inf, -np.inf], np.nan).fillna(0.0)

    return X_train, X_test, y_train, y_test


def instanciar_modelos():
    """Retorna os 6 algoritmos recomendados para o Tema 04."""
    modelos = {
        "Regressao_Logistica": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(solver="lbfgs", max_iter=1000, random_state=42)),
            ]
        ),
        "Naive_Bayes": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", GaussianNB()),
            ]
        ),
        "KNN_k5": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", KNeighborsClassifier(n_neighbors=5, n_jobs=-1)),
            ]
        ),
        "SVM_Linear": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    CalibratedClassifierCV(
                        LinearSVC(dual=False, tol=1e-3, random_state=42, max_iter=2000), cv=3
                    ),
                ),
            ]
        ),
        "Random_Forest": RandomForestClassifier(
            n_estimators=150, max_depth=20, random_state=42, n_jobs=-1
        ),
    }

    if TEM_XGBOOST:
        modelos["XGBoost"] = XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        )
    else:
        modelos["Gradient_Boosting"] = HistGradientBoostingClassifier(
            max_iter=200, max_depth=6, learning_rate=0.1, random_state=42
        )

    return modelos


def avaliar_cenario(X_train, X_test, y_train, y_test, nome_cenario: str):
    """Treina os algoritmos em um cenário e retorna a tabela de métricas e os modelos."""
    resultados = []
    modelos_treinados = {}

    print(f"\n=== Executando {nome_cenario} ({X_train.shape[1]} atributos) ===")
    for nome, modelo in instanciar_modelos().items():
        inicio = time.perf_counter()
        print(f"Treinando {nome}...", end=" ", flush=True)
        modelo.fit(X_train, y_train)
        y_pred = modelo.predict(X_test)
        y_prob = modelo.predict_proba(X_test)[:, 1]
        duracao = time.perf_counter() - inicio
        print(f"concluído em {duracao:.1f}s")

        resultados.append(
            {
                "Cenario": nome_cenario,
                "Modelo": nome,
                "Accuracy": round(accuracy_score(y_test, y_pred), 5),
                "Precision": round(precision_score(y_test, y_pred), 5),
                "Recall": round(recall_score(y_test, y_pred), 5),
                "F1_Score": round(f1_score(y_test, y_pred), 5),
                "ROC_AUC": round(roc_auc_score(y_test, y_prob), 5),
                "Tempo_s": round(duracao, 1),
            }
        )
        modelos_treinados[nome] = modelo

    df_res = pd.DataFrame(resultados).sort_values(by="F1_Score", ascending=False)
    print(df_res.to_string(index=False))
    return df_res, modelos_treinados


def salvar_grafico_importancia(rf_model, colunas, caminho_saida: Path, titulo: str):
    """Salva gráfico de barras horizontais com os 15 atributos mais importantes."""
    importancias = pd.Series(rf_model.feature_importances_, index=colunas).sort_values(
        ascending=True
    )
    top15 = importancias.tail(15)

    plt.figure(figsize=(10, 6))
    top15.plot(kind="barh", color="#1f77b4")
    plt.title(titulo)
    plt.xlabel("Importância Relativa (Gini)")
    plt.tight_layout()
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(caminho_saida, dpi=150)
    plt.close()


def executar_pipeline_supervisionado():
    DIR_MODELS.mkdir(parents=True, exist_ok=True)
    DIR_FIGURES.mkdir(parents=True, exist_ok=True)

    X_train, X_test, y_train, y_test = carregar_treino_teste()
    X_train, X_test, y_train, y_test = preparar_matrizes(X_train, X_test, y_train, y_test)

    # Cenário A: Base completa (com URLSimilarityIndex)
    res_com, modelos_com = avaliar_cenario(
        X_train, X_test, y_train, y_test, "Cenario_A_Com_URLSimilarityIndex"
    )
    salvar_grafico_importancia(
        modelos_com["Random_Forest"],
        X_train.columns,
        DIR_FIGURES / "06-importancia-com-similaridade.png",
        "Top 15 Atributos - Com URLSimilarityIndex",
    )

    # Cenário B: Sem URLSimilarityIndex (teste de generalização exigido no Tema 04)
    col_sim = next((c for c in X_train.columns if c.lower() == "urlsimilarityindex"), None)
    if col_sim is not None:
        X_train_sem = X_train.drop(columns=[col_sim])
        X_test_sem = X_test.drop(columns=[col_sim])
        res_sem, modelos_sem = avaliar_cenario(
            X_train_sem, X_test_sem, y_train, y_test, "Cenario_B_Sem_URLSimilarityIndex"
        )
        salvar_grafico_importancia(
            modelos_sem["Random_Forest"],
            X_train_sem.columns,
            DIR_FIGURES / "07-importancia-sem-similaridade.png",
            "Top 15 Atributos - Sem URLSimilarityIndex (Generalização)",
        )
        tabela_final = pd.concat([res_com, res_sem], ignore_index=True)

        melhor_nome_b = res_sem.iloc[0]["Modelo"]
        melhor_modelo_b = modelos_sem[melhor_nome_b]
        pred_b = melhor_modelo_b.predict(X_test_sem)
        print(f"\nRelatório detalhado ({melhor_nome_b} - Cenário B):")
        print(classification_report(y_test, pred_b, target_names=["Legítimo (0)", "Phishing (1)"]))
        print("Matriz de Confusão:\n", confusion_matrix(y_test, pred_b))
    else:
        tabela_final = res_com

    tabela_final.to_csv(DIR_REPORTS / "resultados_supervisionado.csv", index=False)

    # Salva o melhor modelo do Cenário A para deploy
    melhor_nome_a = res_com.iloc[0]["Modelo"]
    artefato = {
        "modelo": modelos_com[melhor_nome_a],
        "nome_modelo": melhor_nome_a,
        "colunas": list(X_train.columns),
    }
    caminho_modelo = DIR_MODELS / "classificador_phishing.joblib"
    joblib.dump(artefato, caminho_modelo)
    print(f"\nModelo '{melhor_nome_a}' salvo em: {caminho_modelo}")


if __name__ == "__main__":
    executar_pipeline_supervisionado()
