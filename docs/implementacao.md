# Implementação

Um resultado só é útil quando quem decide consegue acessá-lo. Esta página descreve **como a
entrega chega ao usuário**, como ela é mantida e como o projeto é encerrado. A
[avaliação](avaliacao.md) decidiu **iterar** antes de qualquer uso operacional do
classificador; por isso a implantação aqui é a de um **protótipo de triagem** e de um
**relatório descritivo** de marcas, ambos reproduzíveis a partir do repositório.

## Plano de implantação

Os consumidores são os solicitantes dos objetivos. O analista de triagem precisa de uma
segunda opinião rápida sobre um link, sem abrir o link. O responsável pela conscientização
precisa saber que marcas usar nos exemplos do mês. Quem mantém o modelo precisa saber se os
dados novos ainda se parecem com os de treino.

| Entrega | Consumidor | Meio | Frequência |
|:---|:---|:---|:---|
| Escore lexical, grupo da Parte 3 e ressalvas de uma URL digitada | analista de triagem do SOC | app Streamlit local (`uv run invoke app`), aba **Avaliar URL** | sob demanda |
| Ranking de marcas por mês, com cobertura | responsável pela conscientização | aba **Marcas por mês** do app; [Análise temporal](analise-temporal.md); `reports/temporal/ranking_marcas.csv` | mensal, a cada snapshot |
| Detecção por mês e PSI dos atributos | quem mantém o modelo | aba **Monitoramento** do app; `reports/integracao/*.csv` | mensal, a cada snapshot |

```mermaid
flowchart LR
    A["PhishTank online-valid<br/>1 requisição ou arquivo baixado"] --> B["invoke phishtank<br/>manifesto, SHA-256, qualidade"]
    U["UCI 967 · PhiUSIIL"] --> P["invoke ingestao preparacao<br/>contrato de dados"]
    P --> L["invoke lexical<br/>classificador_lexical.joblib"]
    B --> T["invoke temporal<br/>ranking, sazonalidade, verificação"]
    B --> I["invoke integracao<br/>detecção, K-Means, PSI"]
    L --> I
    P --> I
    T --> R["reports/ e docs/<br/>agregados sem URL"]
    I --> R
    L --> APP["app Streamlit<br/>URL tratada como texto"]
    R --> APP
```

**O que dispara a atualização.** A execução é manual e mensal. Quem mantém o projeto roda
`uv run invoke phishtank --novo` (uma requisição; ou `--arquivo` com um download oficial),
depois `uv run invoke temporal integracao`, e faz o commit dos agregados em `reports/` e das
figuras em `docs/imagens/`. O snapshot fica só local, em `data/external/phishtank/<data UTC>/`.
O app lê os modelos de `models/` e os agregados de `reports/`, então mostra sempre o último
snapshot processado.

**O app** (`src/deployment/app.py` e `src/deployment/inferencia.py`):

- recebe uma URL como texto, calcula os atributos com `parse_url` e `lexical_features` e
  **nunca acessa o endereço**: não há requisição, DNS nem download. O teste
  `tests/test_inferencia.py` bloqueia a rede e falha se algo tentar acessá-la;
- mostra o escore do classificador lexical, o limiar de 0,173 escolhido na validação, a
  decisão, o grupo do K-Means e o escore das variantes de diagnóstico;
- mostra as ressalvas na tela: o formato das legítimas da PhiUSIIL, o peso de `http` e de
  caminho e o fato de o escore não ser veredito.

```bash
uv run invoke app      # abre em http://localhost:8501
```

**Comportamento quando falha.**

| Falha | Comportamento | Quem age |
|:---|:---|:---|
| Feed recusa a coleta (HTTP 429 ou outro erro) | nenhuma nova tentativa; o erro mostra status e cabeçalhos de limite; as análises seguem com o último snapshot validado | quem mantém: tenta no próximo ciclo ou importa um download oficial com `--arquivo` |
| Arquivo local diferente do manifesto | `validate_snapshot` interrompe a execução | quem mantém: restaura o snapshot ou coleta outro |
| Cabeçalho do CSV diferente do documentado | importação recusada; o download automático guarda o arquivo para inspeção e `read_feed` falha | quem mantém: revisa o formato do feed e o código |
| URL digitada no app não é HTTP(S) válida | o app mostra "URL não interpretável" e não calcula escore | analista |

## Monitoramento e manutenção

| O que monitorar | Como | Periodicidade | Ação se desviar |
|:---|:---|:---|:---|
| Execução e integridade | `manifesto.json` e SHA-256; `invoke phishtank` valida o snapshot | a cada coleta | coletar de novo no próximo ciclo |
| Volumetria do feed | linhas e período em `reports/temporal/qualidade_phishtank.json`; 41.567 linhas em 19/12/2026 | a cada coleta | queda brusca costuma ser falha de origem: conferir antes de comparar meses |
| Cobertura de marca | `fracao_com_marca` em `cobertura_por_janela.csv`; de 12% a 41% por mês no snapshot atual | a cada coleta | mês com menos de 50 denúncias com marca: publicar só as primeiras posições |
| URLs não interpretáveis | `urls_nao_interpretaveis` em `resumo_integracao.json` (20 no snapshot atual) | a cada coleta | aumento forte indica mudança de formato do feed |
| Desvio de distribuição | PSI por atributo e mês em `psi_por_janela.csv` (faixas: < 0,10 estável; 0,10–0,25 atenção; > 0,25 mudança) | a cada coleta | `url_tld` e `url_path_chars` já estão em mudança (PSI > 1); acompanhar se outros atributos entram nessa faixa |
| Taxa de detecção | revocação por mês em `deteccao_por_janela.csv` (96,2% a 98,9% hoje) | a cada coleta | abaixo de 90% em um mês: revisar o classificador e as URLs que escaparam (por estrutura, sem expor URL) |

A taxa de detecção é a única métrica de desempenho que o feed permite: ele só tem phishing.
A precisão em tráfego real, que decide a carga de alertas falsos, **não é monitorável** com as
fontes atuais.

### Retreinamento

Não há retreino por calendário: sem dado novo **rotulado com legítimas**, retreinar com a
mesma PhiUSIIL repete o mesmo modelo. O retreino entra quando houver uma fonte de URLs
legítimas com caminho e data de captura, ou quando a detecção mensal cair abaixo de 90%
**e** o PSI mostrar mudança em atributos além de `url_tld` e `url_path_chars`. Para
reproduzir o treino atual:

```bash
uv run invoke ingestao preparacao lexical
```

O artefato `models/classificador_lexical.joblib` guarda o modelo, o perfil, a lista de
atributos, o limiar, a regra do limiar, a semente e a versão do scikit-learn.

## Reprodução ponta a ponta

```bash
uv sync --locked
uv run invoke ingestao preparacao              # Parte 1: snapshot UCI e contrato
uv run python -m src.model.treinamento         # Parte 2 (sobrescreve reports/ e models/)
uv run python -m src.model.nao_supervisionado  # Parte 3
uv run invoke phishtank                        # Parte 4: valida o snapshot local ou coleta 1 vez
uv run invoke lexical temporal integracao      # Parte 4: classificador, Objetivo 3 e integração
uv run invoke notebooks                        # notebooks 01 e 02
uv run invoke lint test build                  # ruff, pytest e mkdocs
```

Sem snapshot local, `invoke phishtank` faz **uma** requisição ao feed. Com um arquivo oficial
já baixado, use `uv run invoke phishtank --arquivo caminho/online-valid.csv`. Os testes usam
dados sintéticos e não acessam a rede.

## Relatório final

| Artefato | Local |
|:---|:---|
| Relatório consolidado (site da documentação) | `docs/` (`uv run invoke docs` ou `uv run invoke build`) |
| Avaliação do projeto | [Avaliação dos resultados](avaliacao.md) |
| Resultados do Objetivo 3 e integração | [Análise temporal e integração](analise-temporal.md) |
| Apresentação | [Roteiro da apresentação final](apresentacoes/roteiro-final.md) e o `README.md` |

## Revisão do projeto

- **O que deu certo** — o contrato de dados da Parte 1 permitiu que três pessoas trabalhassem
  sobre a mesma base sem retrabalho de preparação; snapshots com hash e sementes fixas deram
  resultados reproduzíveis; regras de segurança (URL só como texto, só agregados) seguidas em
  todas as partes.
- **O que poderia ter sido melhor** — os critérios de aceite foram escritos cedo, mas não
  foram conferidos a cada entrega: as métricas do Objetivo 1 e a leitura crítica do ~100%
  ficaram para a integração. A dependência do PhishTank deveria ter sido resolvida antes
  (chave de API ou coleta antecipada), porque o limite do serviço é por rede.
- **O que fazer diferente** — conferir cada entrega contra os critérios antes do *merge*;
  desconfiar de métricas perfeitas e medir atributos isolados logo na modelagem; coletar
  fontes externas com limite de uso no início do projeto e guardar o snapshot.

Após o encerramento, o repositório fica sob responsabilidade da equipe, com o README como
ponto de entrada. Os dados não são redistribuídos: cada pessoa obtém a PhiUSIIL na UCI e o
feed no PhishTank, sujeitos aos termos de cada fonte ([Fonte dos dados](fonte-dados.md)).
