# Metodologia

## CRISP-DM

O *Cross-Industry Standard Process for Data Mining* organiza projetos de dados
em seis fases. As fases são iterativas. Uma descoberta sobre a cobertura da base,
por exemplo, pode levar a uma revisão do critério de aceite ou exigir outra
fonte de dados.

![Ciclo da metodologia CRISP-DM](imagens/flow_crispdm.png)

| Fase | Aplicação no projeto |
|---|---|
| Entendimento de negócio | Definir o cenário de triagem, o que cada pergunta ajuda a decidir e como verificar as entregas. |
| Entendimento dos dados | Obter a fonte, verificar esquema e classes, descrever variáveis e explorar as distribuições relevantes. |
| Preparação dos dados | Tratar problemas justificados, produzir partições reproduzíveis e disponibilizar atributos, rótulos e identificadores. |
| Modelagem | Selecionar técnicas e planejar experimentos de classificação e descoberta de padrões. |
| Avaliação | Comparar os resultados com os critérios de negócio e revisar as limitações do experimento. |
| Implantação | Planejar como integrar, apresentar e acompanhar os resultados. |

### Responsabilidades e entregas

| Parte | Responsabilidade | Saída esperada |
|---|---|---|
| 1 | Entendimento de negócio, coleta, entendimento dos dados, EDA e preparação | Canvas, critérios, fontes, base auditada, partições, notebook e contrato de dados. |
| 2 | Aprendizado supervisionado | Experimentos comparáveis com e sem `URLSimilarityIndex`, validação interna por grupos e avaliação no teste reservado. |
| 3 | Aprendizado não supervisionado | Agrupamentos ou outros padrões, perfil dos grupos e avaliação posterior com rótulos quando pertinente. |
| 4 | Análise temporal, integração, implementação e finalização | Análise de cobertura e marcas, integração e avaliação das entregas e apresentação do projeto. |

### Regra de ouro para Phishing e URLs maliciosas

O documento acadêmico determina que o treino e o teste supervisionados
respeitem o tempo ou o dia de captura e que os rótulos da modelagem não
supervisionada sejam usados apenas na avaliação posterior. A PhiUSIIL
carece de horários ou dias de captura utilizáveis. O recorte por domínio
registrável foi adotado como alternativa metodológica para reduzir repetição entre
partições e responder sobre domínios separados. A capacidade de generalizar ao
longo do tempo depende de dados com data de captura. A regra e as armadilhas
metodológicas constam no documento *Os 20 temas de DevSecOps*, páginas 1, 9 e 10.

## Análise exploratória

![Etapas gerais de uma análise exploratória](imagens/eda-steps.png)

A auditoria global verifica a qualidade e viabiliza a divisão. Com o treino
fixado, a EDA compara distribuições, frequências e associações para orientar os
experimentos do primeiro objetivo. Diferenças observadas descrevem uma amostra
da base e a associação entre atributos e classes. Inferências causais ou sobre
campanhas exigem evidências adicionais. As decisões de atributos da etapa não
supervisionada se baseiam na disponibilidade e na origem das variáveis.

## Tecnologia e ferramentas

| Ferramenta | Papel na Parte 1 |
|---|---|
| Git | Acompanhar mudanças locais e colaborar em branches. |
| Python e uv | Executar o código e reproduzir o ambiente a partir do lockfile. |
| Invoke | Encadear tarefas de ingestão, preparação, análise e validação. |
| pandas, NumPy e Matplotlib | Validar dados, calcular estatísticas e desenhar figuras. |
| scikit-learn | Apoiar o particionamento e fornecer o pré-processamento para uso posterior. |
| JupyterLab | Estudar a EDA e reproduzir a análise por objetivo. |
| Pytest, Ruff e pre-commit | Verificar comportamento, estilo e arquivos antes de um commit. |
| MkDocs | Navegar pela documentação acadêmica e gerar o site local. |
