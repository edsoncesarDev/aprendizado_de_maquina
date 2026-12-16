# Modelagem Supervisionada — Detecção de Phishing (Tema 04)

## 1. Estratégia de Particionamento e Prevenção de Vazamento
Para evitar vazamento de dados (*data leakage*) entre URLs pertencentes ao mesmo domínio, utilizou-se a partição previamente estruturada por grupos na etapa de preparação (`data/processed/phiusiil`), composta por:

* **Conjunto de Treino:** 189.866 registros distribuídos em 158.166 grupos distintos.
* **Conjunto de Teste:** 45.028 registros distribuídos em 39.542 grupos distintos.

Nenhuma divisão aleatória posterior foi aplicada, garantindo que domínios avaliados no teste nunca tenham sido vistos durante o ajuste dos parâmetros.

## 2. Adequação de Variáveis e Alvo para Classificação
Antes do treinamento dos algoritmos, aplicaram-se quatro transformações específicas para o domínio de segurança cibernética:

1. **Padronização da Classe Positiva (Inversão de Rótulo):** Na base original *PhiUSIIL Phishing URL* (UCI ID 967), o valor `1` representa URLs legítimas e `0` representa phishing. O alvo foi invertido para o padrão de detecção de ameaças (**`1 = Phishing`** e **`0 = Legítimo`**), alinhando a interpretação de *Precision* e *Recall* ao objetivo operacional de bloquear ataques.
2. **Controle de Cardinalidade:** Colunas textuais e identificadores únicos (`URL`, `Domain`, `Title`, `TLD` e `FILENAME`) foram removidos antes da matriz de treino para evitar a explosão dimensional causada por *One-Hot Encoding* direto.
3. **Engenharia de Variável Ordinal:** Criou-se o atributo ordinal `nivel_subdominio_ord` a partir da contagem de subdomínios (`NoOfSubDomain`), discretizado por regra de negócio em três níveis crescentes de suspeita: `0` (ausência de subdomínio), `1` (uso padrão, 1 subdomínio) e `2` (múltiplos subdomínios, ≥ 2).
4. **Escalonamento Seletivo:** Aplicou-se `StandardScaler` exclusivamente dentro de `Pipeline` para os modelos sensíveis à magnitude e distância entre variáveis (Regressão Logística, Naive Bayes, KNN e SVM Linear), mantendo os valores originais para os modelos baseados em árvores de decisão.

## 3. Algoritmos Comparados
Foram treinadas e avaliadas seis abordagens cobrindo diferentes famílias de aprendizado supervisionado:

* **Baselines Lineares e Probabilísticos:** `Regressao_Logistica` (`solver="lbfgs"`, `max_iter=1000`) e `Naive_Bayes` (`GaussianNB`).
* **Distância e Margem:** `KNN_k5` (`KNeighborsClassifier` com $k=5$ vizinhos) e `SVM_Linear` (`LinearSVC` calibrado via `CalibratedClassifierCV` com 3 folds para estimação de probabilidades).
* **Ensembles Baseados em Árvores:** `Random_Forest` (150 estimadores, profundidade máxima 20) e `XGBoost` (200 estimadores, profundidade 6, taxa de aprendizado 0,1).

## 4. Desenho Experimental (Com e Sem `URLSimilarityIndex`)
Conforme exigido na especificação do Tema 04, cada algoritmo foi submetido a dois cenários experimentais idênticos:

* **Cenário A (`Cenario_A_Com_URLSimilarityIndex`):** Treinamento utilizando todos os 62 atributos numéricos e ordinais tratados, incluindo o índice de similaridade lexical da URL.
* **Cenário B (`Cenario_B_Sem_URLSimilarityIndex`):** Remoção explícita da coluna `URLSimilarityIndex` (61 atributos restantes) para avaliar a capacidade real de generalização dos classificadores quando confrontados com domínios inéditos que não imitam marcas conhecidas.