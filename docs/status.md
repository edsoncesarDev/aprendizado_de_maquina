# Status do projeto

## Parte 1 · Dados e preparação

| Entrega | Evidência observada |
|---|---|
| Entendimento de negócio e critérios | Três objetivos sobre phishing e URLs maliciosas, Canvas e metas de avaliação em [negócio](entendimento-negocio.md) e [critérios de sucesso](criterios-sucesso.md) |
| Origem e dicionário | UCI 967 conferida por hashes. UCI 327 e DOCX verificados. Campos e cobertura do PhishTank documentados. |
| Qualidade e preparação | 235.795 linhas na origem e 234.894 no supervisionado. A base não supervisionada tem 234.895 registros, com um rótulo de avaliação ausente por conflito. |
| Separação por domínio | 189.866 registros de treino e 45.028 de teste. Sobreposição de grupos, IDs e URLs igual a zero. |
| Reprodutibilidade | Uma geração independente reproduziu os seis Parquets e os dois JSONs tratados byte a byte. |
| Perfis de atributos | Perfis com e sem índice verificados no treino. O perfil não supervisionado tem seleção fixa de atributos e rótulos em uma relação separada. |
| EDA do objetivo 1 | Notebook executado no treino com cinco figuras e nove tabelas de apoio. Os resultados estão na [análise exploratória](analise-exploratoria.md). |
| Validações locais | Ruff, Pytest, pre-commit nos arquivos da entrega e build estrito do MkDocs passaram. |

O diagnóstico e o contrato estão em [entendimento dos dados](entendimento-dados.md)
e [preparação dos dados](preparacao.md).

## Parte 2 · Aprendizado supervisionado

| Entrega | Evidência observada |
|---|---|
| Experimentos com e sem `URLSimilarityIndex` | 6 algoritmos × 2 cenários no teste reservado, F1 de 0,994 a 1,0 (`reports/resultados_supervisionado.csv`). |
| Modelo serializado | Floresta aleatória do cenário A com 62 colunas (`models/classificador_phishing.joblib`). |
| Pontos registrados na avaliação | Métricas do Objetivo 1 não calculadas para esse modelo; atributos da página separam as classes sozinhos; o modelo não se aplica a URLs novas. Ver [Avaliação](avaliacao.md#revisao-do-processo). |

## Parte 3 · Aprendizado não supervisionado

| Entrega | Evidência observada |
|---|---|
| Agrupamentos | K-Means K=2 (silhueta 0,839), Ward, DBSCAN em atributos (5 grupos, 3,9% de ruído) e em n-gramas, PCA. |
| Confronto posterior | ARI de 0,015 (K-Means) e 0,250 (DBSCAN em atributos) com os rótulos. Detalhes em [modelagem não supervisionada](modelagem-nao-supervisionada.md). |
| Reprodução na Parte 4 | K-Means reajustado com a mesma semente reproduziu os grupos (230.311 e 4.584) e foi exportado em `models/kmeans_lexical.joblib`. |

## Parte 4 · Tempo, integração e finalização

| Entrega | Evidência observada |
|---|---|
| Snapshot do PhishTank | 41.567 linhas de 19/12/2026, SHA-256 `c8af86ac…`, 9,1% com marca (`reports/temporal/qualidade_phishtank.json`). |
| Objetivo 3 | Ranking de marcas em 6 meses completos, sazonalidade e tempo até verificação. Allegro lidera todos os meses. [Análise temporal](analise-temporal.md). |
| Classificador lexical | CV agrupada por domínio, limiar de 0,173 na validação; no teste, AP 0,998 (prevalência 0,405), 7,7 FP por 1.000 legítimas. Sem `https` e caminho, a revocação cai para 60%. |
| Integração | Detecção de 96% a 99% por mês no PhishTank; PSI > 1 em `url_tld` e `url_path_chars`. |
| App | Streamlit com avaliação de URL como texto, ranking e monitoramento (`uv run invoke app`). |
| Avaliação e implementação | 9 de 10 critérios atendidos e 1 parcial; decisão de iterar. [Avaliação](avaliacao.md) e [Implementação](implementacao.md). |
| Validações locais | `ruff check` e `ruff format --check` em `src` e `tasks.py`, `pytest` (34 testes, sem rede) e `mkdocs build --strict` passaram em 19/12/2026. |

## Pendências

| Pendência | Depende de |
|---|---|
| Avaliação com divisão temporal | Fonte com data de captura para legítimas e phishing. |
| Comparação entre snapshots do PhishTank | Coletas periódicas com chave de API. |
| Métricas completas para o modelo de 62 colunas e testes de `treinamento.py` | Decisão da equipe da Parte 2. |
| Precisão do classificador em tráfego real | URLs legítimas com caminho, fora do formato da PhiUSIIL. |

A PhiUSIIL não tem data de captura por linha. A generalização temporal foi lida só pela
revocação mensal no PhishTank, que contém apenas phishing.
