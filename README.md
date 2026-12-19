# Detecção de Phishing utilizando Machine Learning aplicado à Segurança da Informação

Colaboradores recebem diariamente links por e-mail e outros canais. Filtros
baseados em listas de bloqueio dependem de registros conhecidos e podem deixar
passar ameaças novas. Este projeto acadêmico usa dados públicos rotulados para
investigar sinais de phishing em URLs e páginas web e preparar experimentos
voltados à triagem defensiva em um SOC (Centro de Operações de Segurança).

## Objetivos e resultados chave

| Objetivo de negócio | Resultado verificável | Parte |
|---|---|---|
| Identificar características que separam sites legítimos de phishing | Obter uma base auditável, descrever diferenças no treino e medir a detecção em domínios separados, com e sem `URLSimilarityIndex`. | 1 e 2 |
| Identificar famílias ou padrões de campanha | Descrever perfis que possam ser revisados por analistas, com validação dos achados após o agrupamento. | 3 |
| Identificar as marcas mais imitadas ao longo do tempo | Produzir um ranking por período com cobertura e limitações explícitas. | 4 |

Os [critérios de sucesso](docs/criterios-sucesso.md) definem as evidências
esperadas. O [status do projeto](docs/status.md) registra os resultados
verificados e as pendências.

## Conteúdo

| Artefato | Finalidade |
|---|---|
| [Notebook do objetivo 1](notebooks/01-obj1-caracteristicas-phishing.ipynb) | Explorar as características de URLs no treino com tabelas e figuras reproduzíveis. |
| [Documentação CRISP-DM](docs/index.md) | Acompanhar o negócio, as fontes, a qualidade, a EDA e o contrato de dados. |
| [Dicionário de dados](references/dicionario-de-dados.md) | Consultar tipos, origem, uso na preparação e riscos metodológicos de cada campo. |
| `reports/figures/` | Consultar as figuras geradas pelo notebook. |
| `data/processed/phiusiil/` | Consultar as partições e o relatório de qualidade. |
| `data/processed/eda/` | Consultar as tabelas que servem de base às figuras. |

As URLs da base devem ser tratadas como texto. Os comandos de coleta consultam a
fonte oficial dos arquivos de dados. As análises trabalham com os arquivos
locais.

## Utilização

Use o terminal na raiz do repositório local. O [uv](https://docs.astral.sh/uv/)
usa a versão do Python definida em [`.python-version`](.python-version) e as
dependências registradas em [`uv.lock`](uv.lock).

```bash
uv sync --locked
uv run pre-commit install
uv run invoke --list
uv run invoke ingestao preparacao notebooks
uv run invoke lint test build
```

`ingestao` obtém o snapshot principal da UCI, `preparacao` valida e produz as
partições e `notebooks` executa a EDA e atualiza os agregados. O build gera a
documentação estática em `site/`. Para estudar o notebook no JupyterLab ou servir
a documentação localmente, use o comando correspondente.

```bash
uv run invoke lab
uv run invoke docs
```

A [preparação dos dados](docs/preparacao.md) descreve o uso das saídas pelas
próximas partes.

## Desenvolvedores

| Integrante | Responsabilidade | Identificação |
|---|---|---|
| 1 | Entendimento do negócio, coleta, EDA e preparação dos dados | Edson César |
| 2 | Aprendizado supervisionado | Pendente de preenchimento pela equipe |
| 3 | Aprendizado não supervisionado | Pendente de preenchimento pela equipe |
| 4 | Análise temporal, integração e finalização | Pendente de preenchimento pela equipe |

O template é creditado a Aislan Freitas no [`pyproject.toml`](pyproject.toml).

## Organização de diretórios

```text
.
├── .github/                # Templates de issues/PRs e CODEOWNERS
├── data/
│   ├── external/           # Bases complementares
│   ├── processed/          # Dados tratados, partições e agregados
│   └── raw/                # Snapshot original imutável
├── docs/                   # Documentação CRISP-DM com MkDocs
├── models/                 # Artefatos de modelagem das partes seguintes
├── notebooks/              # Cadernos no formato NN-objN-nome.ipynb
├── references/             # Dicionário de dados, referências e materiais de estudo
├── reports/
│   └── figures/            # Figuras das análises
├── src/
│   ├── data/               # Ingestão, preparação e rotinas reutilizadas pela EDA
│   ├── deployment/         # Integração e implantação
│   └── model/              # Modelagem
├── tests/                  # Testes automatizados
├── .pre-commit-config.yaml # Hooks de qualidade e remoção de outputs de notebooks
├── .python-version         # Versão do interpretador
├── LICENSE                 # Licença do projeto
├── mkdocs.yml              # Configuração e navegação da documentação
├── pyproject.toml          # Configuração do pacote e dependências diretas
├── uv.lock                 # Versões resolvidas das dependências
└── tasks.py                # Automação com Invoke
```
