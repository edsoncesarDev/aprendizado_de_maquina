# Entendimento dos dados

## Dados iniciais

A inspeção usa o CSV bruto do [snapshot UCI 967](fonte-dados.md). O
diagnóstico completo antecede a separação por domínio. As análises que
comparam atributos por classe usam apenas a partição de treino no
[notebook do objetivo 1](analise-exploratoria.md).

## Descrição dos dados

Cada linha é uma observação de URL ou página web. Uma mesma URL pode aparecer
em observações distintas. A tabela achatada tem 235.795 linhas, 56 colunas
físicas, 100.945 rótulos `0` (42,81% phishing) e 134.850 rótulos `1`
(57,19% legítimo). O leitor tipado produz 41 inteiros anuláveis, 10 reais
anuláveis e cinco colunas de texto.

| Dimensão | Tipo e exemplos | Origem |
|---|---|---|
| Identificação | Texto de `URL` e `Title`. Nominais de alta cardinalidade `Domain` e `FILENAME` | UCI 967 |
| Estrutura do endereço | Contagens discretas `URLLength`, `DomainLength`, `NoOfSubDomain`. Sufixo nominal `TLD`. Indicadores binários `IsDomainIP`, `IsHTTPS` | UCI 967 |
| Página e captura | `HasFavicon` binário, `NoOfImage`, `NoOfJS` e `NoOfExternalRef` discretos | UCI 967 |
| Medidas derivadas | Contínuas `URLSimilarityIndex`, `TLDLegitimateProb` e taxas de caracteres | UCI 967 |
| Desfecho | `label` binário de origem, com phishing igual a `0` | UCI 967 |
| Ordinais naturais | Atributos ternários de risco, como `URL_Length` e `SSLfinal_State` | UCI 327 |
| Tempo e marca | `submission_time`, `verification_time` e `target` nominal | PhishTank |

O dicionário único `references/dicionario-de-dados.md` preserva a grafia
original, explica o significado e a origem das variáveis e indica os riscos e
as transformações. A tabela da UCI apresenta alguns escores como inteiros, mas
o CSV contém frações em `URLSimilarityIndex` e `CharContinuationRate`.

## Qualidade dos dados

| Verificação no bruto | Resultado | Consequência |
|---|---:|---|
| Células ausentes com leitura tipada | 0 | A preparação não precisa estimar valores ausentes para este snapshot |
| Linhas idênticas nas 56 colunas | 0 | Igualdade de linha completa não basta para detectar observações repetidas |
| Ocorrências adicionais da mesma URL textual | 425 | A URL precisa ser verificada separadamente para evitar repetição entre partições |
| URLs textuais com rótulos conflitantes | 0 | O diagnóstico também verifica conflitos após a normalização |
| Chaves canônicas com rótulos conflitantes | 1 chave, 2 linhas | A matriz supervisionada descarta as duas linhas. A matriz não supervisionada retém a chave, com rótulo ausente para avaliação futura. |
| Valores distintos de `FILENAME` | 235.795 | Identificador de origem fora da matriz |
| Valores distintos de `URL`, `Domain` e `Title` | 235.370, 220.086 e 197.874 | One-hot nessas colunas criaria centenas de milhares de indicadores ligados à identidade |
| Valores distintos de `TLD` | 695 | A distribuição agregada serve para entender a amostra e sua origem |
| Colunas numéricas constantes | 0 | O relatório por coluna permite conferir amplitude e cardinalidade |
| Perfil de atributos repetido sem os quatro identificadores e o alvo | 808 ocorrências adicionais | Igualdade entre atributos publicados pode ocorrer em páginas diferentes. A unidade de deduplicação é a URL comparável |

A leitura trata célula vazia como ausente e preserva o texto literal `na`.
As 19 ocorrências de `na` no campo `TLD` correspondem a hosts com esse
sufixo. As cinco ocorrências textuais de `na` em `Title` têm `HasTitle = 1`.
Há 32.714 linhas com `HasTitle = 0`, situação semântica registrada pelo
atributo de origem, separada da contagem de células nulas.

O campo `URLLength` diverge de `len(URL)` em 187.151 linhas, `IsHTTPS`
diverge do esquema em 493, `Domain` diverge do host em 36 e `IsDomainIP`
diverge da interpretação do host em 30. A coleta original pode incluir
convenções que o CSV não explica por completo. As colunas publicadas ficam
disponíveis para auditoria. O contrato de modelagem usa atributos lexicais
recalculados do texto, com definições explícitas. A condição `HTTPS` no
esquema não prova que o certificado é válido ou que a página é segura.

### Extremos e medidas descritivas

Perfil descritivo do bruto, usado para controle de qualidade. Os valores
abaixo correspondem às colunas publicadas na UCI.

| Atributo | Mínimo | Mediana | Máximo |
|---|---:|---:|---:|
| `URLLength` | 13 | 27 | 6.097 |
| `DomainLength` | 4 | 20 | 110 |
| `NoOfSubDomain` | 0 | 1 | 10 |
| `URLSimilarityIndex` | 0,155574352 | 100 | 100 |
| `LineOfCode` | 2 | 429 | 442.666 |
| `LargestLineLength` | 22 | 1.090 | 13.975.732 |
| `NoOfImage` | 0 | 8 | 8.956 |
| `NoOfJS` | 0 | 6 | 6.957 |
| `NoOfExternalRef` | 0 | 10 | 27.516 |

Um extremo dentro do domínio admitido pode refletir uma página incomum ou
uma decisão de extração dos autores. A preparação preserva esses valores
para auditoria. As figuras de treino usam faixas finais abertas, e as
tabelas exploratórias mostram medianas, percentis e extremos.

## Cobertura frente aos critérios de sucesso

| Objetivo | Cobertura |
|---|---|
| O1 · Sinais que diferenciam as classes | Há atributos e os dois rótulos para descrever o treino e preparar um teste externo ao grupo de domínio. Métricas de um detector dependem da Parte 2. |
| O2 · Famílias ou padrões | Há atributos para descrever semelhanças. A base carece de uma verdade de campo sobre famílias e campanhas, e os rótulos binários só servem para avaliação posterior. |
| O3 · Marcas ao longo do tempo | A PhiUSIIL não tem horário de captura nem marca-alvo. O PhishTank oferece horários de submissão/verificação e possíveis marcas em outro processo de coleta. |

A origem heterogênea dos registros pode introduzir sinais do protocolo de
coleta. Divisão por domínio controla uma fonte de dependência, enquanto
generalização temporal exigiria datas confiáveis e um recorte futuro.
