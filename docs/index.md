# Detecção de Phishing utilizando Machine Learning aplicado à Segurança da Informação

## Introdução

Phishing usa mensagens ou páginas enganosas para induzir pessoas a fornecer
informações ou realizar ações em benefício de terceiros. No cenário de
**Phishing e URLs maliciosas**, colaboradores recebem muitos links e o filtro
de e-mail depende de listas de bloqueio. O projeto analisa características de
URLs e páginas para estudar sinais que possam complementar a triagem de segurança.

## Dados do projeto

A entidade de análise é a URL e sua página associada. A Parte 1 usa a base
pública PhiUSIIL da UCI, com rótulos originais `0` para phishing e `1` para
legítimo. As bases complementares atendem a perguntas sobre atributos ordinais e
tempo. Suas condições de uso e papéis estão nas [fontes de dados](fonte-dados.md).

### Levantamento inicial

| Atividade | Etapa |
|---|---|
| Análise exploratória e preparação | Parte 1 |
| Classificação binária | Parte 2 |
| Descoberta de padrões e perfis | Parte 3 |
| Série temporal, análise de marcas e integração | Parte 4 |

### Nível de acesso

As fontes do projeto são públicas e têm regras próprias de uso e atribuição. O
processamento é local. A documentação usa resultados agregados e exemplos
fictícios ou neutralizados, pois as URLs de entrada podem levar a páginas
perigosas.

### Objetivos de negócio

1. Quais características separam sites legítimos de phishing?
2. Quais famílias ou padrões de campanha podem ser identificados?
3. Quais marcas são mais imitadas ao longo do tempo?

As perguntas orientam os [objetivos e critérios de aceite](criterios-sucesso.md).

## Sobre o projeto

### Histórico do documento

| Versão | Descrição |
|---|---|
| Parte 1 | Adaptação da documentação ao tema Phishing e URLs maliciosas e definição das entregas por parte. |

### Dados do solicitante

O solicitante do cenário acadêmico é representado pelas funções de segurança,
resposta a incidentes e conscientização. A identificação nominal de um
solicitante está pendente de preenchimento pela equipe.

### Dados da equipe técnica

A equipe é formada por quatro integrantes. Edson César é responsável pela
Parte 1. A [metodologia](metodologia.md#responsabilidades-e-entregas) detalha
a divisão das responsabilidades.
