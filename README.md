# Detecção de Phishing utilizando Machine Learning aplicado à Segurança da Informação

Trabalho final da disciplina de Aprendizado de Máquina (pós-graduação em cibersegurança),
**Tema 04 · Phishing e URLs maliciosas** do documento *Os 20 temas de DevSecOps*. O projeto
segue o CRISP-DM do entendimento do negócio à implantação, com dados públicos, código
reproduzível e documentação em [`docs/`](docs/index.md).

Colaboradores recebem diariamente links por e-mail e outros canais. Filtros baseados em
listas de bloqueio dependem de registros conhecidos e podem deixar passar ameaças novas. O
projeto investiga que sinais da URL ajudam a triagem de um SOC (Centro de Operações de
Segurança), que padrões de campanha aparecem e quais marcas os golpes imitam ao longo do tempo.

## Resultados em uma página

| Pergunta de negócio | O que encontramos | Onde ver |
|---|---|---|
| **1. Que características separam legítimo de phishing?** | Com só o texto da URL, um classificador lexical chega a **AP 0,998** no teste (prevalência 0,405) e **7,7 alertas falsos por 1.000 URLs legítimas**, com limiar escolhido na validação agrupada por domínio. O número é inflado por um artefato da base: **100% das legítimas usam `https` e nenhuma tem caminho**. Sem esses dois sinais, a revocação cai de 99% para 60%. | [Modelagem](docs/modelagem.md) |
| **2. Que famílias ou padrões de campanha existem?** | Agrupamentos separam perfis de formato: URLs longas com consulta (4.584, todas phishing), endereços IPFS e cadeias repetidas. Os grupos orientam a investigação, mas **não provam campanha** (ARI de 0,015 a 0,250 com os rótulos). | [Modelagem não supervisionada](docs/modelagem-nao-supervisionada.md) |
| **3. Que marcas são mais imitadas ao longo do tempo?** | No snapshot do PhishTank de 19/12/2026, **Allegro** lidera os 6 meses completos (jun a nov/2026), seguida por **Amazon.com**, **Internal Revenue Service** e **Facebook**. As denúncias se concentram em dias úteis (79,6%), com pico na sexta; a verificação leva 10 a 13 minutos na mediana. | [Análise temporal e integração](docs/analise-temporal.md) |
| **Integração e tempo** | O classificador treinado na PhiUSIIL detecta **96% a 99%** do phishing do PhishTank por mês, mas o PSI mostra que o phishing recente difere da base em TLD e em uso de `https`. | [Análise temporal e integração](docs/analise-temporal.md) |

**Decisão do projeto: iterar.** O ranking de marcas e os perfis de agrupamento podem ser usados
como material descritivo. O classificador fica entregue como **protótipo de triagem**, não como
bloqueio: sua precisão em tráfego real é desconhecida, porque a base não tem legítimas com
caminho. A justificativa, critério a critério, está em [Avaliação dos resultados](docs/avaliacao.md).

## Por onde começar

| Se você quer… | Leia |
|---|---|
| entender o problema, os objetivos e os critérios de aceite | [Entendimento do negócio](docs/entendimento-negocio.md) · [Critérios de sucesso](docs/criterios-sucesso.md) |
| conhecer os dados e suas armadilhas | [Fonte dos dados](docs/fonte-dados.md) · [Análise exploratória](docs/analise-exploratoria.md) · [Dicionário](references/dicionario-de-dados.md) |
| ver os modelos e as métricas | [Modelagem](docs/modelagem.md) · [Modelagem não supervisionada](docs/modelagem-nao-supervisionada.md) |
| ver marcas, tempo e integração | [Análise temporal e integração](docs/analise-temporal.md) · [notebook 02](notebooks/02-obj3-marcas-tempo.ipynb) |
| saber se os objetivos foram atendidos | [Avaliação dos resultados](docs/avaliacao.md) |
| usar o app e manter o projeto | [Implementação](docs/implementacao.md) |
| um roteiro de apresentação | [Apresentação final](docs/apresentacoes/roteiro-final.md) |

## Dados

| Base | Papel | Observação |
|---|---|---|
| [PhiUSIIL](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) (UCI 967, CC BY 4.0) | principal: 235.795 URLs rotuladas, rótulo `0` = phishing e `1` = legítimo | sem data de captura nem marca-alvo; divisão treino/teste por domínio registrável |
| [PhishTank `online-valid`](https://phishtank.org/developer_info.php) | eixo temporal e marca-alvo: 41.567 casos verificados e online | só phishing; snapshot local com hash, **não versionado** |

As URLs das duas bases são potencialmente maliciosas. O código só as lê como texto: nunca abre,
resolve ou baixa os endereços. Documentação, figuras e relatórios versionados mostram apenas
agregados.

## Utilização

Requisitos: [uv](https://docs.astral.sh/uv/) (usa o Python 3.12 de
[`.python-version`](.python-version) e as versões de [`uv.lock`](uv.lock)). Na raiz do
repositório:

```bash
uv sync --locked
uv run invoke --list
```

Reprodução ponta a ponta:

```bash
uv run invoke ingestao preparacao              # Parte 1: snapshot UCI, validação e contrato de dados
uv run python -m src.model.treinamento         # Parte 2: experimentos supervisionados
uv run python -m src.model.nao_supervisionado  # Parte 3: agrupamentos
uv run invoke phishtank                        # Parte 4: coleta 1 vez ou valida o snapshot local
uv run invoke lexical temporal integracao      # Parte 4: classificador, marcas no tempo e integração
uv run invoke notebooks                        # executa os notebooks 01 e 02
uv run invoke lint test build                  # ruff, pytest (sem rede) e mkdocs
```

O feed do PhishTank tem limite de requisições por rede. Se a coleta for recusada, baixe o
`online-valid.csv` no endereço oficial e importe com
`uv run invoke phishtank --arquivo caminho/online-valid.csv`. Os scripts das Partes 2 e 3
sobrescrevem arquivos versionados em `reports/` e `models/`.

**App de triagem** (avalia uma URL digitada, sem acessá-la; mostra o ranking de marcas e o
monitoramento):

```bash
uv run invoke app          # http://localhost:8501
```

**Documentação** navegável:

```bash
uv run invoke docs         # http://127.0.0.1:8000
```

## Equipe

| Parte | Responsabilidade | Integrante |
|---|---|---|
| 1 | Entendimento do negócio, coleta, EDA e preparação dos dados | Edson César |
| 2 | Aprendizado supervisionado | Arthur Teles |
| 3 | Aprendizado não supervisionado | Endrew |
| 4 | Análise temporal, integração, avaliação, implementação e finalização | Leonardo |

O template do projeto é de Aislan Freitas, creditado no [`pyproject.toml`](pyproject.toml).

## Organização de diretórios

```text
.
├── data/                   # Ignorado pelo git: snapshots e tabelas locais
│   ├── external/phishtank/ # Snapshot do PhishTank com manifesto (Parte 4)
│   ├── processed/          # Contrato de dados, partições e agregados da EDA
│   └── raw/                # Snapshot original da PhiUSIIL
├── docs/                   # Documentação CRISP-DM (MkDocs) e figuras
├── models/                 # Classificadores e K-Means serializados
├── notebooks/              # 01-obj1 (características) e 02-obj3 (marcas e tempo)
├── references/             # Dicionário de dados
├── reports/                # Resultados versionados: Partes 2, 3 e 4 (temporal/, integracao/)
├── src/
│   ├── data/               # Ingestão, preparação, atributos de URL e PhishTank
│   ├── deployment/         # App Streamlit, inferência e monitoramento (PSI)
│   └── model/              # Supervisionado, não supervisionado, lexical, temporal, integração
├── tests/                  # Testes automatizados com dados sintéticos
├── mkdocs.yml              # Navegação da documentação
├── pyproject.toml / uv.lock
└── tasks.py                # Tarefas invoke
```

## Limites

- A PhiUSIIL não tem data de captura: a divisão treino/teste é por domínio, não por tempo.
- Na PhiUSIIL, as legítimas são raízes de domínio com `https`. Resultados próximos de 100% refletem
  esse formato e não estimam o desempenho em tráfego real.
- O PhishTank só tem phishing verificado e ainda online. O eixo temporal tem viés de
  sobrevivência, e a marca é informada em 12% a 41% das denúncias por mês.
