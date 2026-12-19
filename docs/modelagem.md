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

!!! note "Nota da Parte 4 sobre o algoritmo de boosting"
    O código (`src/model/treinamento.py`) usa `XGBClassifier` só se o pacote `xgboost` estiver
    instalado. Ele não está nas dependências do `uv.lock`, então a execução usou
    `HistGradientBoostingClassifier` do scikit-learn, registrado como `Gradient_Boosting` em
    `reports/resultados_supervisionado.csv`. Os resultados abaixo são desse modelo.

## 4. Desenho Experimental (Com e Sem `URLSimilarityIndex`)
Conforme exigido na especificação do Tema 04, cada algoritmo foi submetido a dois cenários experimentais idênticos:

* **Cenário A (`Cenario_A_Com_URLSimilarityIndex`):** Treinamento utilizando todos os 62 atributos numéricos e ordinais tratados, incluindo o índice de similaridade lexical da URL.
* **Cenário B (`Cenario_B_Sem_URLSimilarityIndex`):** Remoção explícita da coluna `URLSimilarityIndex` (61 atributos restantes) para avaliar a capacidade real de generalização dos classificadores quando confrontados com domínios inéditos que não imitam marcas conhecidas.

## 5. Resultados no teste reservado

Métricas dos seis algoritmos nos dois cenários, no teste reservado (45.028 registros), com a
classe positiva `1 = Phishing` e limiar padrão de 0,5. Ordenadas pelo F1 dentro de cada
cenário. Fonte: `reports/resultados_supervisionado.csv`, gerado por
`uv run python -m src.model.treinamento`.

| Cenário | Modelo | Acurácia | Precisão | Revocação | F1 | ROC AUC | Tempo (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| A · com `URLSimilarityIndex` | Random_Forest | 1,0 | 1,0 | 1,0 | 1,0 | 1,0 | 7,5 |
| A · com `URLSimilarityIndex` | Gradient_Boosting | 1,0 | 1,0 | 1,0 | 1,0 | 1,0 | 5,5 |
| A · com `URLSimilarityIndex` | SVM_Linear | 0,99984 | 1,0 | 0,99962 | 0,99981 | 0,99995 | 3,5 |
| A · com `URLSimilarityIndex` | Regressao_Logistica | 0,99978 | 1,0 | 0,99945 | 0,99973 | 1,0 | 0,9 |
| A · com `URLSimilarityIndex` | Naive_Bayes | 0,99978 | 0,99945 | 1,0 | 0,99973 | 0,99987 | 0,8 |
| A · com `URLSimilarityIndex` | KNN_k5 | 0,99887 | 0,99929 | 0,99792 | 0,9986 | 0,99952 | 48,8 |
| B · sem `URLSimilarityIndex` | Random_Forest | 0,99998 | 1,0 | 0,99995 | 0,99997 | 1,0 | 10,6 |
| B · sem `URLSimilarityIndex` | Gradient_Boosting | 0,99989 | 0,99995 | 0,99978 | 0,99986 | 1,0 | 5,1 |
| B · sem `URLSimilarityIndex` | SVM_Linear | 0,99918 | 0,99967 | 0,9983 | 0,99899 | 0,99993 | 3,4 |
| B · sem `URLSimilarityIndex` | Regressao_Logistica | 0,99918 | 0,99945 | 0,99852 | 0,99899 | 0,99998 | 0,9 |
| B · sem `URLSimilarityIndex` | KNN_k5 | 0,99811 | 0,99841 | 0,99693 | 0,99767 | 0,99939 | 48,4 |
| B · sem `URLSimilarityIndex` | Naive_Bayes | 0,99556 | 0,99945 | 0,98959 | 0,99449 | 0,99981 | 0,7 |

O `Random_Forest` do cenário A foi serializado em `models/classificador_phishing.joblib`.

## 6. Importância dos atributos

Importância de Gini das 15 colunas mais usadas pela floresta aleatória em cada cenário
(figuras geradas por `treinamento.py`). Sem `URLSimilarityIndex`, a importância se espalha
por atributos da página e escores derivados.

![Top 15 atributos com URLSimilarityIndex](imagens/06-importancia-com-similaridade.png)

![Top 15 atributos sem URLSimilarityIndex](imagens/07-importancia-sem-similaridade.png)

## 7. Classificador lexical da Parte 4

O modelo das seções 5 e 6 usa 62 colunas, muitas obtidas ao **abrir a página** (contagem de
imagens, scripts, linhas de código, links). Ele não se aplica a uma URL que chega num alerta e
ainda não foi visitada. Para a integração com o PhishTank e para o app, a Parte 4 treinou um
classificador só com atributos do **texto da URL**, sem alterar o trabalho da Parte 2.

**Protocolo** (`src/model/lexical.py`, `uv run invoke lexical`):

- atributos: perfil `sem_similaridade` do contrato da Parte 1 (10 contagens lexicais,
  `url_scheme_is_https` e `url_tld`), com o `build_preprocessor` do contrato e regressão
  logística;
- registros unidos por `record_id`; phishing (código `0`) é o evento positivo;
- validação cruzada no treino com 5 dobras **agrupadas por `domain_group`**
  (`StratifiedGroupKFold`, semente 42): nenhum domínio aparece em duas dobras;
- **limiar** escolhido nas previsões fora da dobra: a maior revocação com taxa de falsos
  positivos de no máximo 1% (10 por 1.000 legítimas). Resultado: **0,173**;
- uma única avaliação no teste reservado.

| Conjunto | AP | Prevalência | Precisão | Revocação | Taxa de FP | FP por 1.000 legítimas |
|---|---:|---:|---:|---:|---:|---:|
| Validação, 5 dobras (AP: média ± desvio; demais no limiar, fora da dobra) | 0,9979 ± 0,0002 | 0,431 | 0,987 | 0,990 | 1,00% | 10,0 |
| **Teste, limiar 0,173** | **0,9978** | **0,405** | **0,989** | **0,991** | **0,77%** | **7,7** |
| Teste, limiar 0,5 (referência) | 0,9978 | 0,405 | 0,999 | 0,979 | 0,06% | 0,6 |

Matriz de confusão no teste, limiar 0,173:

| | Previsto legítimo | Previsto phishing |
|---|---:|---:|
| **Legítimo** (26.781) | 26.576 | 205 |
| **Phishing** (18.247) | 164 | 18.083 |

Fonte: `reports/integracao/classificador_lexical.json` e `classificador_lexical_cv.csv`. A AP
de 0,998 fica muito acima da referência da prevalência (0,405), e o limiar escolhido na
validação mantém a taxa de falsos positivos do teste (0,77%) dentro da regra de 1%.

### Com e sem `URLSimilarityIndex` no mesmo protocolo

O Objetivo 1 pede os dois experimentos com a mesma divisão, métrica e protocolo, com as etapas
aprendidas ajustadas dentro de cada dobra. A Parte 4 repetiu o protocolo acima com o perfil
`com_similaridade` do contrato (o mesmo modelo, mais `URLSimilarityIndex`):

| Perfil | AP validação | AP teste | Limiar | Precisão | Revocação | FP por 1.000 legítimas | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `sem_similaridade` | 0,9979 ± 0,0002 | 0,9978 | 0,173 | 0,9888 | 0,9910 | 7,7 | 205 | 164 |
| `com_similaridade` | 0,9999 ± 0,0000 | 0,9999 | 0,007 | 0,9999 | 0,9997 | 0,07 | 2 | 5 |

Fonte: `reports/integracao/classificador_lexical.json`, variantes `lexical_contrato` e
`com_similaridade`. O índice leva o modelo de 205 para 2 falsos positivos no teste. A
separação **não depende só dele**: sem o índice a AP continua em 0,998. O tema pede que a
equipe explique a acurácia que só existe com `URLSimilarityIndex`; aqui ela existe também sem
ele, e a explicação está no artefato `https`/caminho, medido a seguir. A variante com o índice
fica fora do modelo exportado, porque ele não pode ser calculado para uma URL nova.

### Quanto vem do artefato de coleta?

A EDA mostrou que 100% das legítimas da PhiUSIIL usam `https` e nenhuma tem caminho. Duas
variantes, com o mesmo protocolo, medem o peso disso:

| Variante | AP validação | AP teste | Limiar | Precisão | Revocação | FP por 1.000 legítimas |
|---|---:|---:|---:|---:|---:|---:|
| Perfil do contrato | 0,998 | 0,998 | 0,173 | 0,989 | 0,991 | 7,7 |
| Sem `https` e sem `url_path_chars` | 0,913 | 0,890 | 0,757 | 0,977 | 0,601 | 9,4 |
| Só host (`url_host_chars`, `url_host_is_ip`, `url_tld`) | 0,820 | 0,797 | 0,803 | 0,964 | 0,387 | 9,9 |

Com a mesma carga de alertas (cerca de 1% de falsos positivos), tirar os dois sinais do
artefato derruba a revocação de 99% para 60%. Os atributos lexicais têm poder real (AP de 0,89
sem eles, contra 0,405 da prevalência), mas a maior parte da separação perfeita vem do formato
das legítimas da base. O modelo serializado (`models/classificador_lexical.joblib`) guarda o
perfil, a lista de atributos, o limiar e as duas variantes de diagnóstico.

## 8. Leitura crítica dos resultados supervisionados (Parte 4)

A Parte 2 concluiu que o cenário B "comprova" a generalização. Os números não sustentam essa
leitura. No teste, **7 das 61 colunas numéricas separam as classes sozinhas** com ROC AUC de
pelo menos 0,95:

| Atributo | AUC isolada | Origem |
|---|---:|---|
| `URLSimilarityIndex` | 0,996 | escore derivado |
| `LineOfCode` | 0,992 | página HTML |
| `NoOfExternalRef` | 0,990 | página HTML |
| `NoOfImage` | 0,987 | página HTML |
| `NoOfJS` | 0,978 | página HTML |
| `NoOfSelfRef` | 0,974 | página HTML |
| `NoOfCSS` | 0,964 | página HTML |

Fonte: `reports/integracao/auc_atributos_isolados.csv` (`uv run python -m
src.model.diagnostico`). Remover `URLSimilarityIndex` deixa outros seis atributos quase
perfeitos, todos da página: páginas de phishing na base são menores e mais simples que as
legítimas, que parecem páginas iniciais de sites grandes. Isso descreve o **processo de coleta
da PhiUSIIL**, e um modelo com ~100% nessa base não deve ser lido como ~100% em produção. Os
atributos lexicais isolados ficam entre 0,50 e 0,78.

A consequência prática está na seção 7 e em
[Análise temporal e integração](analise-temporal.md): só atributos do texto da URL se aplicam
a URLs novas, e mesmo eles herdam o artefato `https`/caminho.

## 9. Saídas e reprodução

| Artefato | Gerado por |
|---|---|
| `reports/resultados_supervisionado.csv`, `models/classificador_phishing.joblib`, figuras 06 e 07 | `uv run python -m src.model.treinamento` (Parte 2) |
| `reports/integracao/classificador_lexical*.{json,csv}`, `models/classificador_lexical.joblib` | `uv run invoke lexical` (Parte 4) |
| `reports/integracao/auc_atributos_isolados.csv` | `uv run python -m src.model.diagnostico` (Parte 4) |

`treinamento.py` sobrescreve arquivos versionados; rode-o numa cópia ou restaure com
`git checkout -- reports models docs/imagens` se só precisar dos números.
