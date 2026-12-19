# Análise exploratória

## Mapa dos notebooks

| Notebook | Objetivo de negócio | Recorte | Saída |
|---|---|---|---|
| `notebooks/01-obj1-caracteristicas-phishing.ipynb` | O1. Quais características separam URLs legítimas de phishing? | URLs do PhiUSIIL na partição de treino | Cinco figuras agregadas e nove tabelas de apoio |

Os demais objetivos dependem da identificação de padrões e de informações temporais sobre
marcas. O planejamento dessas análises está nos [critérios de sucesso](criterios-sucesso.md).

## Desenho da EDA

O [diagnóstico de qualidade](entendimento-dados.md) usa o snapshot completo para verificar
esquema, ausências, duplicatas, conflitos, domínio e rótulos antes da divisão. A análise
exploratória que orienta a investigação de atributos usa somente o treino. Em `src/data/eda.py`,
`load_training_data` lê os IDs marcados como `train` no manifesto de partições e usa esses IDs
para filtrar e alinhar atributos e rótulos.

| Figura em `reports/figures/` | Pergunta | Método | Uso em segurança e limites |
|---|---|---|---|
| `01-classes-treino.png` | Como as classes estão representadas? | Contagem e percentual sobre todo o treino | A composição ajuda a interpretar métricas da etapa supervisionada. A frequência da amostra depende da coleta. |
| `02-estrutura-e-https.png` | Quais diferenças de comprimento, subdomínio e HTTPS aparecem entre as classes? | Faixas fixas de comprimento e contagem com faixa final aberta. HTTPS usa as duas categorias originais. | Os perfis orientam a triagem. Um site malicioso pode usar HTTPS, e URLs longas também têm usos legítimos. |
| `03-tld.png` | Quais sufixos são mais frequentes? | Oito valores válidos de `TLD` mais frequentes no treino, com categorias agregadas para os demais e valores fora do formato. | O contexto de sufixo pode apoiar a investigação. A seleção da fonte influencia a frequência e impede interpretar o gráfico como reputação do sufixo. |
| `04-associacoes.png` | Quais atributos numéricos se movem juntos? | Correlação de Spearman entre onze medidas de URL, página e atributos derivados. | Relações fortes apontam possíveis redundâncias ou efeitos da composição da base. Correlação mede associação, com causalidade indeterminada. |
| `05-similaridade.png` | Quão distintas são as distribuições do `URLSimilarityIndex`? | Histograma em faixas fixas e contagem separada do valor exato 100. | Uma separação forte exige examinar a procedência do cálculo e a disponibilidade da referência durante a previsão. |

### Escolhas metodológicas

- Os gráficos comparativos usam o total de registros **da respectiva classe** como denominador.
  Assim, a maior classe tem a mesma escala relativa que a menor.
- Os resumos numéricos registram média, desvio-padrão, extremos e percentis. A mediana ajuda
  a descrever o valor típico; as faixas finais dos histogramas incluem valores de cauda.
- O gráfico de `TLD` usa um único rótulo DNS ASCII por categoria e agrega valores fora do
  formato em uma faixa própria. Identificadores completos ficam fora das saídas.
- A matriz de Spearman resume associações no treino combinado. A mistura das classes pode
  fortalecer ou enfraquecer cada coeficiente.
- O índice de similaridade vem pronto da fonte. O artigo apresenta a técnica como uma forma
  de medir similaridade visual de URLs. A procedência da referência e a independência entre
  seu cálculo e os rótulos ou partições precisam ser verificadas antes de usar o índice como
  sinal operacional. [Artigo de Prasad e Chandra](https://doi.org/10.1016/j.cose.2023.103545)
- A tabela da UCI descreve `TLDLegitimateProb`, `URLCharProb`, `CharContinuationRate` e
  `URLTitleMatchScore` como derivados. Um índice derivado pode depender de estatísticas
  globais, da amostra de referência ou de conteúdo da página. O
  [contrato de preparação](preparacao.md) define os recortes entregues à próxima etapa.
  [Ficha PhiUSIIL na UCI](https://archive.ics.uci.edu/dataset/967/phiusiil%2Bphishing%2Burl%2Bdataset)

## Resultados no treino

| Figura | Achado observado |
|---|---|
| Classes | Entre 189.866 linhas há 81.798 phishing (43,08%) e 108.068 legítimas (56,92%). A proporção serve de referência para ler as métricas da Parte 2. |
| Estrutura e HTTPS | As medianas de `URLLength` são 34 para phishing e 26 para legítimas, e as de `DomainLength` são 22 e 19. Um subdomínio aparece em 63,50% e 85,03%, respectivamente. `IsHTTPS = 1` aparece em 49,91% dos phishing e em 100% dos legítimos. A concentração em ambas as classes limita o uso isolado de HTTPS para triagem. |
| TLD | `.com` é o valor mais frequente nas duas classes (43,38% em phishing e 51,00% em legítimas). A frequência de `.app` foi 6,21% e 0,11%, e a de `.org` foi 2,03% e 12,24%. A distribuição é sensível à origem das amostras. |
| Associações | As correlações de Spearman de `URLLength` com `DomainLength` e de `NoOfImage` com `NoOfExternalRef` são 0,79 e 0,82. Representam dependência entre sinais já disponíveis na amostra, sem estabelecer causa ou ganho preditivo. |
| Similaridade | O índice vale exatamente 100 em 108.068 legítimas (100%) e em 626 phishing (0,77%). A origem da referência usada no cálculo exige verificação antes de tratar essa separação como evidência de desempenho fora da amostra. |

As medidas obtidas diretamente da URL confirmam diferenças de representação.
O esquema `https` aparece em 49,42% dos phishing e em todos os legítimos, com
399 divergências no atributo publicado dentro da primeira classe.
`URLLength` difere do comprimento literal em 42.230 phishing (51,63%) e em
todos os legítimos. Caminho com mais de um caractere aparece em 27,51% dos
phishing e a consulta não vazia em 6,17%. Nenhum registro legítimo do treino
apresenta essas duas condições. Assim, até atributos lexicais calculados
localmente podem refletir convenções de coleta e formatação. Essas frequências
orientam a interpretação do experimento supervisionado e não alteram a
seleção fixa de atributos para a via não supervisionada.

## Reprodução

Após a ingestão e a preparação, execute na raiz do projeto:

```bash
uv run invoke notebooks
```

O notebook-fonte é mantido sem saídas. A função `generate_eda`, em `src/data/eda.py`, grava
as figuras e suas tabelas no mesmo processamento. Abra o notebook com `uv run invoke lab`
para examinar as células e figuras. Consulte as etapas anteriores em
[Preparação dos dados](preparacao.md).

## Dados por trás de cada gráfico

| Figura em `reports/figures/` | Tabelas em `data/processed/eda/` |
|---|---|
| `01-classes-treino.png` | `classes_treino.csv` |
| `02-estrutura-e-https.png` | `estrutura_treino.csv` e `https_treino.csv` |
| `03-tld.png` | `tld_treino.csv` |
| `04-associacoes.png` | `spearman_treino.csv` |
| `05-similaridade.png` | `similaridade_treino.csv` e `similaridade_100_treino.csv` |
| Apoio para inspecionar extremos | `estatisticas_treino.csv` |
| Comparação dos atributos publicados com o texto da URL | `contrastes_url_treino.csv` |

Os CSVs são gravados em UTF-8, com vírgula como separador e ponto como marcador decimal.
As colunas `n_0` e `n_1` são contagens de phishing e legítimo. As colunas `pct_0` e
`pct_1` são percentuais dentro de cada classe. Em `classes_treino.csv`, `pct` é o
percentual sobre o treino inteiro. A página de [fontes](fonte-dados.md) atribui o PhiUSIIL aos
autores e apresenta a licença CC BY 4.0.
