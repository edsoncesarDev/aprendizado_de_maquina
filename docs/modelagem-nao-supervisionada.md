\# Modelagem não supervisionada



Esta página descreve a \*\*Parte 3\*\*: agrupamento de URLs sem usar o rótulo, para responder ao

objetivo 2 dos \[critérios de sucesso](criterios-sucesso.md), "identificar famílias ou padrões

de campanha". Código em `src/model/nao\_supervisionado.py`. Resultados em

`reports/nao\_supervisionado/`.



\## Problema



Existem grupos de URLs com formato parecido que um analista de resposta a incidentes possa

investigar como possíveis famílias de campanha? O rótulo (phishing ou legítimo) fica fora do

agrupamento e só é consultado depois, para avaliar os grupos.



\## Unidade de análise



Um registro por \*\*URL canônica\*\* (`record\_id`), com 234.895 registros em

`nao\_supervisionado.parquet`. A Parte 1 consolida URLs equivalentes numa única linha, o que

evita que uma mesma URL repetida forme um grupo sozinha.



\## Variáveis



Duas entradas, ambas sem rótulo:



1\. \*\*Dez atributos numéricos\*\* (`UNSUPERVISED`, definidos na Parte 1 e calculados só a partir do

&#x20;  texto da URL). Não entram rótulo, identificadores, sufixo (TLD), esquema HTTP/HTTPS nem

&#x20;  escores derivados da amostra.

2\. \*\*O texto da URL\*\*, em `identificadores.parquet`, usado apenas no experimento de n-gramas.

&#x20;  É uma extensão declarada: o texto não carrega o rótulo.



| Variável | Tipo | O que representa |

|:---|:---|:---|

| `url\_chars`, `url\_host\_chars`, `url\_path\_chars`, `url\_query\_chars` | Discreta | Comprimento da URL, do host, do caminho e da consulta |

| `url\_digits`, `url\_letters` | Discreta | Quantidade de dígitos e de letras |

| `url\_percent\_signs`, `url\_equal\_signs`, `url\_ampersands` | Discreta | Contagem de `%`, `=` e `\&` |

| `url\_host\_is\_ip` | Binária | Host é um endereço IP |

| Texto da URL | Texto | Sequências de 3 caracteres (n-gramas) |



\### Pré-processamento



\- \*\*`log1p`\*\* nas contagens, porque têm cauda longa (poucas URLs muito longas dominariam a

&#x20; distância).

\- \*\*`StandardScaler`\*\*, para que as variáveis tenham escala comparável.

\- \*\*n-gramas:\*\* TF-IDF de sequências de 3 caracteres (mínimo de 5 URLs por n-grama), redução

&#x20; para 50 dimensões com SVD e normalização, de modo que a distância euclidiana aproxime a do

&#x20; cosseno.

\- Não há ausentes na matriz numérica nem variável categórica, portanto não há codificação.



\## Técnicas



| Técnica | Dados | Por que | Configuração |

|:---|:---|:---|:---|

| K-Means | 10 atributos, base inteira | Variáveis numéricas padronizadas e grupos compactos | K de 2 a 10, escolhido pela silhueta (calculada em 10.000 registros) |

| Hierárquica (Ward) | 10 atributos, amostra de 5.000 | Confirmar o K-Means por outro método, sem partir de centros | K de 2 a 8, pela silhueta. Amostra, porque a matriz de distâncias cresce com o quadrado de n |

| DBSCAN | 10 atributos, amostra de 20.000 | Não exige o número de grupos e marca ruído | `eps = 0,8` e `min\_samples = 20` |

| DBSCAN sobre n-gramas | Texto da URL, amostra de 10.000 | Agrupar por conteúdo do endereço, como sugere o PDF do tema | `eps = 0,689` (quantil 0,9 da distância ao 10º vizinho) e `min\_samples = 10` |

| PCA | 10 atributos | Visualizar os grupos em duas dimensões | Os dois primeiros componentes explicam 48% e 18% da variância |



As amostras usam a semente 42, e a de 10.000 URLs é parte da de 20.000. K-Prototypes e Apriori,

também citados no PDF do tema, não foram feitos: exigem pacotes novos e, no Apriori, a base UCI

327, que o projeto não obtém.



```mermaid

flowchart LR

&#x20;   A\["nao\_supervisionado.parquet<br/>e texto da URL"] --> B\["log1p + padronização<br/>ou TF-IDF + SVD"]

&#x20;   B --> C\["K-Means, Hierárquica,<br/>DBSCAN e DBSCAN em n-gramas"]

&#x20;   C --> D\["Perfil de cada grupo"]

&#x20;   D --> E\["Comparação com rótulos<br/>só depois dos grupos"]

```



\## Avaliação



| Métrica | Leitura |

|:---|:---|

| Silhueta | Maior é melhor (de −1 a 1). Mede o quanto cada ponto está mais perto do próprio grupo que dos outros. |

| Inércia | Menor é melhor, mas sempre cai com mais grupos. Serve só para comparar valores de K. |

| ARI (índice de Rand ajustado) | Perto de 0 é concordância ao acaso. Perto de 1 é concordância total com o rótulo. |

| NMI (informação mútua normalizada) | De 0 a 1. Quanto o agrupamento informa sobre o rótulo. |

| Fração de phishing por grupo | Descreve a composição. Não valida o grupo. |



!!! warning "Ressalvas de métrica"

&#x20;   Com K=2 a silhueta é 0,839, a maior da faixa, mas isso vem de um grupo pequeno de URLs

&#x20;   extremas separado do resto. Com K de 3 a 10 ela fica entre 0,40 e 0,59. Não indica duas

&#x20;   famílias bem definidas. Nos DBSCAN, o ruído (grupo −1) entra no cálculo do ARI e do NMI como

&#x20;   se fosse um grupo.



\## Resultados



| Técnica | Grupos | Ruído | ARI | NMI |

|:---|---:|---:|---:|---:|

| K-Means (K=2) | 2 | — | 0,015 | 0,043 |

| Hierárquica (K=2) | 2 | — | 0,021 | 0,057 |

| DBSCAN sobre atributos | 5 | 3,9% | 0,250 | 0,246 |

| DBSCAN sobre n-gramas | 5 | 2,1% | 0,038 | 0,078 |



Medidos no conjunto todo, os grupos têm pouca concordância com o rótulo. O DBSCAN sobre os

atributos é o que mais se aproxima, e a diferença vem dos grupos pequenos e puros descritos abaixo.



\### K-Means (K=2)



| Grupo | Tamanho | Mediana de `url\_chars` | Caminho | Consulta | Dígitos | Phishing |

|---:|---:|---:|---:|---:|---:|---:|

| 0 | 230.311 | 28 | 0 | 0 | 0 | 41,4% |

| 1 | 4.584 | 138 | 18 | 61 | 19 | 100% |



O grupo 1 reúne URLs longas, com caminho e parâmetros (`=` e `\&`). O grupo 0 reúne URLs curtas, sem

caminho, e mistura as duas classes. O grupo 0 tem uma observação a mais que a soma da tabela de

rótulos (95.461 + 134.849), porque um registro tem rótulo não resolvido pela Parte 1.



\### Hierárquica (Ward, amostra de 5.000)



Com K=2, separou 131 URLs, todas phishing, dos 4.869 registros restantes (41,1% phishing). O

resultado concorda com o K-Means: dois métodos diferentes isolam um pequeno grupo de URLs atípicas.



\### DBSCAN sobre os atributos (amostra de 20.000)



| Grupo | Tamanho | Perfil (mediana) | Phishing |

|---:|---:|:---|---:|

| 0 | 15.565 | Domínio simples, 27 caracteres, sem caminho | 28,0% |

| 1 | 3.495 | 37 caracteres, host de 24 e cerca de 4 dígitos | 90,9% |

| 2 | 22 | Com parâmetros (`=` e `\&`) | 100% |

| 3 | 83 | Host muito longo (74 caracteres), sem caminho | 100% |

| 4 | 48 | Host muito longo (74 caracteres), com caminho | 100% |

| −1 (ruído) | 787 | URLs atípicas | 100% |



\- O \*\*grupo 1\*\* é o principal candidato a família: 3.177 phishing contra 318 legítimas.

\- Os grupos 2, 3, 4 e o ruído somam 940 URLs, \*\*todas phishing\*\*.



!\[Grupos do K-Means no plano do PCA](imagens/08-pca-kmeans.png)



No gráfico, o grupo 0 forma uma nuvem densa e o grupo 1 aparece espalhado, o que reforça que ele

reúne URLs atípicas.



\### DBSCAN sobre n-gramas de URL (amostra de 10.000)



Os n-gramas mais frequentes de cada grupo foram lidos como resumo agregado, sem expor URLs de

phishing.



| Grupo | Tamanho | Phishing | n-gramas principais | Leitura |

|---:|---:|---:|:---|:---|

| 0 | 9.484 | 39,7% | `www.`, `://`, `http` | Grupo geral, sem assinatura própria |

| 1 | 182 | 100% | `ipfs`, `/ip`, `baf`, `afy`, `fyb` | Compatível com links em gateways IPFS, que usam identificadores iniciados por `bafy` |

| 2 | 53 | 100% | `.io/`, `ev-`, `heo`, `nth`, `eon` | Domínios `.io` com um mesmo trecho repetido |

| 3 | 32 | 100% | `kjn`, `kck`, `ckj`, `jnw`, `haa` | Cadeia de letras de aparência aleatória |

| 4 | 37 | 100% | `kck`, `ckj`, `kjn`, `jnw`, `haa` | A mesma cadeia do grupo 3 |

| −1 (ruído) | 212 | 87,7% | `http`, `://` | Só o início da URL é comum |



Os grupos 1 a 4 somam 304 URLs, todas phishing. Os grupos 3 e 4 compartilham a mesma cadeia de

letras, o que sugere um modelo comum de geração de endereços. A leitura de cada grupo é uma

hipótese a confirmar com exemplos.



\## Interpretação e limites



\- \*\*Não prova campanha.\*\* Um grupo com muito phishing mostra que as URLs têm formato parecido.

&#x20; Atribuir uma campanha exigiria evidência externa, como data de captura, infraestrutura

&#x20; compartilhada ou marca-alvo, que esta base não tem.

\- \*\*Possível viés de coleta.\*\* Quase toda a base é de URLs curtas, sem caminho. Que as URLs

&#x20; atípicas sejam 100% phishing pode refletir como a base foi montada, não uma característica

&#x20; geral do phishing. A \[preparação](preparacao.md) já avisa que atributos lexicais podem

&#x20; reproduzir convenções de formatação das fontes.

\- \*\*Poucos atributos.\*\* Os 10 atributos descrevem só o formato do texto. Conteúdo da página,

&#x20; domínio e marca ficam de fora.

\- \*\*Amostras e parâmetros fixos.\*\* Hierárquica e DBSCAN rodam em amostras, e `eps` e

&#x20; `min\_samples` não passaram por varredura. Os grupos pequenos podem mudar com outra amostra.

\- \*\*n-gramas pelo texto da URL.\*\* Os grupos de n-gramas dependem do tamanho do n-grama (3) e do

&#x20; corte de frequência mínima, e a leitura dos trechos é interpretativa.



\## Saídas



| Arquivo | Conteúdo |

|:---|:---|

| `reports/nao\_supervisionado/escolha\_k.csv` | Inércia e silhueta do K-Means para K de 2 a 10 |

| `reports/nao\_supervisionado/perfil\_kmeans.csv`, `kmeans\_vs\_rotulo.csv` | Perfil e composição por classe dos grupos do K-Means |

| `reports/nao\_supervisionado/hierarquico\_escolha\_k.csv`, `perfil\_hierarquico.csv`, `hierarquico\_vs\_rotulo.csv` | Escolha de K, perfil e composição da hierárquica |

| `reports/nao\_supervisionado/perfil\_dbscan.csv`, `dbscan\_vs\_rotulo.csv` | Perfil e composição do DBSCAN sobre os atributos |

| `reports/nao\_supervisionado/ngramas\_dbscan\_grupos.csv` | Tamanho, composição e n-gramas dos grupos do DBSCAN em n-gramas |

| `reports/nao\_supervisionado/pca\_kmeans.png` | Grupos do K-Means no plano do PCA |

| `reports/nao\_supervisionado/resumo.json` | Parâmetros e medidas de cada técnica |



\## Reprodução



```bash

uv run python -m src.data.ingestao

uv run python -m src.data.preparacao

uv run python -m src.model.nao\_supervisionado

```





