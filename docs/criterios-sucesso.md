# Critérios de sucesso

Cada objetivo segue o formato de história de usuário do projeto. As metas
deste documento são propostas acadêmicas da equipe. Os resultados observados na
Parte 1 e as verificações de execução ficam no [status](status.md) e nas páginas
dos artefatos.

## Visão geral

| Nº | Objetivo de negócio | Solicitante no cenário | Entrega principal |
|---|---|---|---|
| 1 | Identificar características que separam sites legítimos de phishing | Analista de triagem do SOC | EDA do treino e avaliação de classificação |
| 2 | Identificar famílias ou padrões de campanha | Analista de resposta a incidentes | Perfis e avaliação posterior dos agrupamentos |
| 3 | Identificar marcas mais imitadas ao longo do tempo | Responsável pela conscientização | Contagens e ranking por período com cobertura explícita |

## 1. Características de URLs e páginas

**Como** analista de triagem do SOC, **quero** entender quais sinais ajudam a
distinguir phishing de links legítimos **para** priorizar a revisão. O objetivo é
medir o poder discriminante dos sinais em domínios reservados e o custo em
alertas sobre URLs legítimas.

- Verificar as contagens dos rótulos na origem, a integridade do snapshot, a
  cobertura das duas classes em cada partição e zero sobreposição de grupos e
  URLs deduplicadas entre treino e teste. A
  [preparação](preparacao.md) especifica as conferências.
- Produzir comparações por classe no treino com figuras e tabelas de apoio,
  cobrindo comprimento, subdomínios, HTTPS, TLD e `URLSimilarityIndex`. A
  [EDA](analise-exploratoria.md) descreve método, resultados e limites.
- Executar, na Parte 2, dois experimentos com a mesma divisão, métrica e
  protocolo, alternando a presença de `URLSimilarityIndex`. Ajustar etapas
  aprendidas dentro do treino de cada dobra e registrar a diferença observada.
- Na Parte 2, medir no teste reservado a precisão, a revocação, a precisão
  média (AP) e a taxa de falsos positivos. Comparar a AP com a referência da
  prevalência de phishing. Para o ponto de operação, registrar o limiar definido
  durante a validação no treino, a matriz de confusão e os falsos positivos por
  1.000 URLs legítimas. A proposta é obter AP acima da referência de prevalência
  e quantificar a carga de alertas. O limite operacional dessa carga depende da
  capacidade real de triagem.

Com phishing como evento positivo e `0` como rótulo original, a precisão
mede a fração de alertas que são phishing. A revocação mede a fração dos
casos de phishing detectados. A taxa de falsos positivos divide os falsos
positivos pela quantidade de exemplos legítimos.

## 2. Padrões recorrentes de campanha

**Como** analista de resposta a incidentes, **quero** conhecer perfis de URLs
semelhantes **para** investigar padrões recorrentes. O objetivo é gerar perfis
interpretáveis e indicar que evidências faltam para atribuí-los a campanhas.

- Disponibilizar uma matriz de atributos sem rótulo e verificar a correspondência
  individual dos registros com o arquivo de rótulos pelo ID de avaliação.
- Na Parte 3, registrar para cada grupo analisado o tamanho, os atributos que o
  caracterizam e um exemplo seguro ou resumo agregado. Quantificar também
  registros marcados como ruído quando o método produzir essa marcação.
- Após fixar os grupos na Parte 3, comparar sua composição com os rótulos
  disponibilizados separadamente e registrar a necessidade de evidência externa
  para atribuição de campanha.

O [contrato de dados](preparacao.md) descreve as entradas deste objetivo. Os
resultados de agrupamento são entregas da Parte 3.

## 3. Marcas imitadas e tempo

**Como** responsável pela conscientização, **quero** ver quais marcas aparecem
com mais frequência por período **para** contextualizar ações educativas. O
objetivo é produzir um ranking reproduzível dentro da cobertura disponível.

- Registrar na Parte 4 a origem dos snapshots, as datas de coleta, os campos de
  tempo empregados, o fuso adotado e a proporção de registros com marca
  informada.
- Calcular contagens por marca em pelo menos duas janelas comparáveis, quando a
  cobertura permitir, com regra explícita de deduplicação por `phish_id`.
- Informar o período coberto, a contagem de marcas ausentes ou desconhecidas e
  o viés do feed de casos verificados e online. Um único recorte dá uma visão
  descritiva daquele snapshot.

As [fontes de dados](fonte-dados.md) documentam a origem e os termos da base
complementar. Os resultados de marcas e tempo são entregas da Parte 4.

## Consolidado dos critérios de aceite

| Objetivo | Evidências da Parte 1 | Evidências previstas |
|---|---|---|
| 1 | Qualidade, partições e EDA. | Comparação supervisionada e avaliação no teste, Parte 2. |
| 2 | Matriz de atributos e vínculo auditável com rótulos. | Perfis e confronto posterior, Parte 3. |
| 3 | Fonte e condições de obtenção documentadas. | Cobertura, agregação e ranking, Parte 4. |

## Pendências de dados

| Pendência | O que permite verificar |
|---|---|
| Timestamp de captura para URLs legítimas e de phishing em fonte apropriada | Generalização temporal no objetivo 1. |
| Evidência externa de pertencimento a uma campanha | Atribuição de campanhas no objetivo 2. |
| Snapshots representativos e cobertura de `target` no PhishTank | Comparação de marcas entre períodos no objetivo 3. |

As perguntas e restrições vêm de *Os 20 temas de DevSecOps*, Encontro 1,
páginas 1, 9 e 10.
