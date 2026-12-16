# Avaliação dos Modelos Supervisionados

## 1. Comparativo de Desempenho entre Cenários
A tabela abaixo consolida as métricas obtidas no conjunto de teste (45.028 registros) para os seis algoritmos nos dois cenários experimentais, ordenadas pelo **F1-Score** da classe positiva (`1 = Phishing`):

| Cenario | Modelo | Accuracy | Precision | Recall | F1_Score | ROC_AUC | Tempo_s |
|---|---|---|---|---|---|---|---|
| Cenario_A_Com_URLSimilarityIndex | Random_Forest | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 7.5 |
| Cenario_A_Com_URLSimilarityIndex | Gradient_Boosting | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 5.5 |
| Cenario_A_Com_URLSimilarityIndex | SVM_Linear | 0.99984 | 1.0 | 0.99962 | 0.99981 | 0.99995 | 3.5 |
| Cenario_A_Com_URLSimilarityIndex | Regressao_Logistica | 0.99978 | 1.0 | 0.99945 | 0.99973 | 1.0 | 0.9 |
| Cenario_A_Com_URLSimilarityIndex | Naive_Bayes | 0.99978 | 0.99945 | 1.0 | 0.99973 | 0.99987 | 0.8 |
| Cenario_A_Com_URLSimilarityIndex | KNN_k5 | 0.99887 | 0.99929 | 0.99792 | 0.9986 | 0.99952 | 48.8 |
| Cenario_B_Sem_URLSimilarityIndex | Random_Forest | 0.99998 | 1.0 | 0.99995 | 0.99997 | 1.0 | 10.6 |
| Cenario_B_Sem_URLSimilarityIndex | Gradient_Boosting | 0.99989 | 0.99995 | 0.99978 | 0.99986 | 1.0 | 5.1 |
| Cenario_B_Sem_URLSimilarityIndex | SVM_Linear | 0.99918 | 0.99967 | 0.9983 | 0.99899 | 0.99993 | 3.4 |
| Cenario_B_Sem_URLSimilarityIndex | Regressao_Logistica | 0.99918 | 0.99945 | 0.99852 | 0.99899 | 0.99998 | 0.9 |
| Cenario_B_Sem_URLSimilarityIndex | KNN_k5 | 0.99811 | 0.99841 | 0.99693 | 0.99767 | 0.99939 | 48.4 |
| Cenario_B_Sem_URLSimilarityIndex | Naive_Bayes | 0.99556 | 0.99945 | 0.98959 | 0.99449 | 0.99981 | 0.7 |

## 2. Análise Crítica das Armadilhas do Tema 04

### Impacto do Atributo `URLSimilarityIndex` (Cenário A vs. Cenário B)
No **Cenário A**, os ensembles baseados em árvores (`Random_Forest` e `XGBoost`) alcançam desempenho próximo da perfeição. A análise de importância de atributos (*Gini Importance*) demonstra que o `URLSimilarityIndex` concentra grande parte do poder de separação entre URLs legítimas e maliciosas, pois mede o grau de semelhança estrutural da URL em relação a domínios legítimos conhecidos.

Quando esse atributo é removido no **Cenário B**, observa-se uma redistribuição clara da importância entre características estruturais e de infraestrutura da página — como `TLDLegitimateProb`, `IsHTTPS`, contagem de links externos, presença de *favicon* e características de subdomínio (`NoOfSubDomain` e `nivel_subdominio_ord`). Esse segundo experimento comprova que os modelos baseados em árvores mantêm alta capacidade de generalização mesmo diante de campanhas de phishing recém-criadas que não copiam diretamente o texto de URLs populares.

![Top 15 Atributos - Com URLSimilarityIndex](imagens/06-importancia-com-similaridade.png)

![Top 15 Atributos - Sem URLSimilarityIndex](imagens/07-importancia-sem-similaridade.png)

### Trade-off Operacional: Precision vs. Recall
Com a inversão do rótulo original (`1 = Phishing`), cada métrica traduz um impacto direto na operação de segurança:

* **Recall (Sensibilidade):** Mede a proporção de ataques reais de phishing que o filtro consegue bloquear antes de chegarem ao colaborador. Falsos negativos representam risco direto de comprometimento de credenciais.
* **Precision (Precisão):** Mede a proporção de bloqueios que eram de fato maliciosos. Falsos positivos geram atrito operacional ao impedir o acesso a sites legítimos de trabalho.

O modelo **`Random_Forest`** apresentou o melhor equilíbrio global entre *Precision*, *Recall* e *ROC-AUC*, sendo selecionado como modelo campeão para serialização e inferência.