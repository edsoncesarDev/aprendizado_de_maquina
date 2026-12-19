# Preparação dos dados

## Arquitetura em camadas

```mermaid
flowchart LR
    A["UCI 967 · ZIP"] --> B["Ingestão · hashes e manifesto"]
    B --> C["CSV bruto · esquema e perfil"]
    C --> D["URLs comparáveis · atributos e grupos"]
    D --> E["Partes 2 e 3 · Parquet, contrato e qualidade"]
    E --> F["EDA · apenas treino"]
```

| Camada | Diretório | Papel |
|---|---|---|
| Bruta | `data/raw/phiusiil/` | ZIP e CSV intactos, mais manifesto da [fonte](fonte-dados.md) |
| Tratada | `data/processed/phiusiil/` | Atributos, rótulos, identificadores, partições, perfil de qualidade e contrato |
| Agregada | `data/processed/eda/` e `reports/figures/` | Tabelas e figuras produzidas no notebook |

A [fonte dos dados](fonte-dados.md) registra o snapshot e a
[análise exploratória](analise-exploratoria.md) mapeia as tabelas agregadas.

## Materialização da camada bruta

`src/data/ingestao.py` usa o ZIP oficial da UCI ou uma cópia indicada com
`--arquivo`. Confere o SHA-256 do ZIP, confirma o nome do único membro,
extrai para um caminho fixo e confere o hash do CSV. Publica o diretório de
snapshot após concluir as verificações. Em uma reexecução,
`validate_snapshot()` confere manifesto, arquivos, tamanhos e hashes. O
mesmo planejamento vale para a saída tratada, que usa um diretório
temporário e confere os hashes do contrato quando o destino já existe.

## Regras de limpeza

| Regra | Decisão e motivo |
|---|---|
| Esquema e valores válidos | `esquema.read_source()` valida os nomes ordenados, tipos, classes e domínios dos valores. Células vazias são ausentes e o marcador textual `na` é preservado. |
| URLs comparáveis | `atributos.parse_url()` interpreta HTTP/HTTPS localmente. Remove espaços externos, normaliza o host, trata a porta padrão e representa caminho vazio como `/`. Preserva o sentido do caminho, da consulta e do fragmento. A chave `record_id` é o SHA-256 da representação canônica. |
| Duplicatas e conflitos | URLs equivalentes com um único rótulo retêm a primeira observação. Se há mais de um rótulo para a mesma chave, a observação sai da matriz supervisionada. A matriz não supervisionada conserva uma ocorrência independente do rótulo e o arquivo auxiliar marca seu rótulo como ausente. |
| Grupos | `atributos.domain_key()` deriva o domínio registrável com o snapshot embarcado da Public Suffix List em `tldextract`, com sufixos privados e acesso offline. Há fallbacks auditados para IP, sufixo desconhecido e host completo. O grupo publicado é um SHA-256 da chave de domínio. |
| Extremos | As faixas válidas são conferidas pelo esquema. Os extremos observados ficam na base. Medianas, escala e codificação de categoria são aprendidas somente durante o ajuste futuro, dentro do treino. |
| Identificadores e origem | `FILENAME`, `URL`, `Domain` e `Title` ficam na tabela de auditoria. O contrato conserva os tipos e grafias da origem e define atributos lexicais recalculados por URL para as próximas fases. |

Um domínio de uma plataforma de hospedagem pode conter muitos usuários.
Considerar sufixos privados ajuda a distinguir inquilinos onde a lista
registrada permite. Subdomínios do mesmo domínio registrável ficam juntos.
Esse agrupamento não detecta automaticamente URLs relacionadas em domínios
distintos ou campanhas compartilhando infraestrutura.

## Partições e conferências

O CSV não contém data ou dia de captura. Para este snapshot, a equipe adota
`GroupShuffleSplit` por domínio com semente 42 e alvo de 20% dos **grupos**
no teste. A proporção de linhas depende do número de observações de cada
grupo. A regra temporal do PDF, p. 1, exige ordem ou dia de captura quando
essas informações existem. Nesta base, a divisão por domínio é um controle
de dependência e não mede generalização temporal.

| Etapa | Registros | Phishing (`0`) | Legítimo (`1`) | Grupos |
|---|---:|---:|---:|---:|
| Origem e URLs interpretáveis | 235.795 | 100.945 | 134.850 | — |
| Após excluir conflito canônico na trilha supervisionada | 235.793 | 100.944 | 134.849 | — |
| Base supervisionada deduplicada | 234.894 | 100.045 | 134.849 | 197.708 |
| Treino | 189.866 | 81.798 | 108.068 | 158.166 |
| Teste | 45.028 | 18.247 | 26.781 | 39.542 |

Das 235.795 URLs interpretáveis, uma chave canônica tinha dois rótulos. A
trilha supervisionada excluiu as duas linhas e depois 899 ocorrências
canônicas adicionais. A trilha não supervisionada consolidou 900 ocorrências
adicionais e manteve 234.895 registros, com um rótulo sem resolução. O teste
representa 19,17% das linhas supervisionadas. As sobreposições de grupo, ID e
URL textual entre treino e teste são zero. Dos registros supervisionados,
207.684 tiveram grupos com sufixo ICANN, 25.840 com sufixo privado, 604
agruparam por IP e 766 por host completo. Há 105 grupos com as duas classes.

`qualidade.json` informa perfis por coluna, contagens por etapa, diferenças
com atributos de origem, grupos, classes por partição e sobreposições de
grupo, ID e URL textual. `contrato.json` associa o snapshot, a semente, as
versões de geração, as listas de atributos e os hashes das saídas ao processo
que os produziu.

## Contrato para as próximas etapas

### Parte 2 · Aprendizado supervisionado

| Relação em `data/processed/phiusiil/` | Chave e conteúdo |
|---|---|
| `atributos.parquet` | `record_id`, atributos publicados sem identificadores e os atributos lexicais recalculados |
| `rotulos.parquet` | `record_id`, `label` de origem com `0` phishing e `1` legítimo |
| `particoes.parquet` | `record_id`, `split` (`train` ou `test`) e `domain_group` para validação agrupada |
| `identificadores.parquet` | `record_id` e os quatro identificadores de origem, para auditoria local |

Vincule as tabelas por `record_id`, com relação um para um, e filtre a
partição antes de ajustar transformações. A lista explícita de
`supervised_profiles` no contrato impede incluir por engano colunas
mantidas só para EDA. Escolha um dos dois perfis:

- `sem_similaridade` usa contagens e sinais inferíveis de uma URL individual,
  incluindo o esquema e o último rótulo do host quando disponível.
- `com_similaridade` usa os mesmos atributos, com a adição de
  `URLSimilarityIndex` para a comparação prevista no tema **Phishing e URLs
  maliciosas**. O artigo propõe similaridade visual, e a EDA mostra concentração
  do índice por classe.
  A documentação consultada não comprova que a sua referência é independente
  dos rótulos ou estará disponível da mesma forma numa previsão futura.
  [Artigo PhiUSIIL](https://doi.org/10.1016/j.cose.2023.103545)

`src.data.atributos.build_preprocessor(perfil)` entrega um
`ColumnTransformer` ainda sem ajuste, com mediana e `StandardScaler` nas
numéricas, categoria reservada para sufixo ausente e one-hot para sufixos
observados no ajuste. Categorias novas são ignoradas pelo codificador. Na
Parte 2, criar uma instância dentro da pipeline do futuro estimador e ajustar
essa pipeline separadamente em cada dobra de validação agrupada no treino.
Use `domain_group` no divisor e mantenha o teste reservado para a avaliação
final. Avalie os dois perfis sobre as mesmas dobras para isolar o efeito do
índice.

Use `pos_label=0` em métricas binárias que aceitam esse parâmetro. Para
precisão média ou curva precisão-revocação, alinhe os escores à probabilidade
da classe `0` consultando `classes_` do futuro estimador, ou construa
explicitamente o indicador de phishing para a API da métrica. Na matriz de
confusão explicite a ordem dos rótulos.

A EDA preserva campos do HTML, de títulos, formulários, redirecionamentos e
contagens de recursos. Esses campos dependem da captura da página, enquanto
derivados como `TLDLegitimateProb` e `URLCharProb` podem carregar
estatísticas de referência. O perfil lexical deixa essas famílias fora.
Até atributos recalculados localmente podem reproduzir convenções de
formatação das fontes, o que limita a extrapolação.

### Parte 3 · Aprendizado não supervisionado

Use `nao_supervisionado.parquet` pelas colunas listadas em
`unsupervised_features`. A seleção é fixa por disponibilidade a partir do
texto, sem rótulo, identificadores, sufixo, esquema HTTP/HTTPS ou escores
derivados da amostra. A coluna `record_id` serve apenas para vínculo.
Para modelos sensíveis a escala, ajustar a transformação nas colunas da
matriz pertinentes ao experimento. A matriz atual é numérica. Extensões com
categoria devem dar a ela um tratamento declarado e sem consulta ao alvo.
Depois do agrupamento, use `rotulos_nao_supervisionado.parquet` pela mesma
chave para a avaliação posterior. A concordância com rótulos de phishing
mede associação e não valida a existência de campanhas.

### Parte 4 · Tempo, marcas e integração

A [documentação de fontes](fonte-dados.md#phishtank-feed-online-valid) reúne
o mecanismo de obtenção do feed PhishTank, os campos disponíveis, os termos e
as limitações de cobertura. A base principal não tem campos temporais nem
marca-alvo. Os resultados da Parte 4, que usam o snapshot do feed e os
atributos lexicais deste contrato, estão em
[Análise temporal e integração](analise-temporal.md).

## Reprodução

```bash
uv run invoke ingestao
uv run invoke preparacao
uv run invoke notebooks
```

Use `uv run python -m src.data.preparacao --destino /caminho/novo` para
gerar outra cópia de forma independente. Compare `contrato.json` e
`qualidade.json` e confira que os totais do treino e do teste somam a base
supervisionada e que as sobreposições são zero.
