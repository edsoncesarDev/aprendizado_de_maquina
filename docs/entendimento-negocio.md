# Entendimento de negócio

O tema **Phishing e URLs maliciosas** descreve uma organização cujos
colaboradores recebem centenas de links por dia. Alguns links de phishing podem
passar pelo filtro enquanto estiverem fora da lista de bloqueio. Um phishing
imita uma entidade confiável para induzir o usuário a entregar credenciais,
efetuar pagamentos ou praticar outras ações sob engano. Entre os impactos
possíveis estão tomada de contas, fraude,
vazamento de dados e trabalho adicional na resposta a incidentes.

Os atributos de URLs e páginas podem ajudar a ordenar suspeitas para um SOC
(Centro de Operações de Segurança). Na triagem, perder um phishing expõe o
colaborador, enquanto um alerta sobre link legítimo ocupa tempo do analista ou
interrompe o trabalho. Essa relação motiva medir ambos os erros. A aplicação
estudada é defensiva e o projeto começa pela análise de uma base pública.

## Marcos negociais

O **objetivo geral** é estudar a viabilidade de detectar phishing por
aprendizado de máquina e usar os resultados para apoiar a priorização e a
conscientização em segurança. A unidade de análise é uma URL e sua página
associada.

| Pergunta de negócio | Objetivo específico | Fases e marcos |
|---|---|---|
| Quais características separam sites legítimos de phishing? | Identificar diferenças observáveis nas classes e avaliar seu poder discriminante. | Parte 1 descreve e prepara os dados. Parte 2 mede a classificação. |
| Quais famílias ou padrões de campanha podem ser identificados? | Descobrir grupos com perfis interpretáveis para orientar a investigação. | Parte 1 prepara atributos para uso sem rótulos. Parte 3 explora os padrões. |
| Quais marcas são mais imitadas ao longo do tempo? | Medir a frequência de marcas por janela temporal com cobertura declarada. | Parte 1 identifica a fonte complementar. Parte 4 avalia a cobertura e faz a análise. |

As evidências e metas esperadas estão nos [critérios de sucesso](criterios-sucesso.md).
O [status do projeto](status.md) indica a situação dos marcos.

## Canvas

| Campo | Definição |
|---|---|
| Problema | A triagem por listas de bloqueio pode deixar passar links novos. A revisão manual de todos os links custa tempo. |
| Beneficiários | Analistas do SOC e de resposta a incidentes, equipe de conscientização e colaboradores que recebem links. São papéis do cenário acadêmico. |
| Decisão apoiada | Priorizar links para revisão, inspecionar padrões recorrentes e ajustar ações de conscientização por marca e período. |
| Unidade de análise | Uma URL e as características da página associada. |
| Insumos | UCI 967 para URLs rotuladas, UCI 327 para sinais ordinais e PhishTank *online-valid* para o recorte de tempo e marcas. |
| Método | CRISP-DM com avaliação quantitativa, trilha de origem e controle de vazamento. |
| Entregas | EDA e dados preparados, experimentos de classificação, perfis exploratórios, análise temporal e integração. |
| Sucesso | Execução reproduzível e verificação por objetivo. Para o classificador, comparar precisão e cobertura do phishing sob carga de alertas mensurável. |
| Limites | Cobertura da fonte, atributos derivados ou dependentes da página, ausência de tempo de captura na UCI 967 e possíveis vieses de amostragem. |

## Avaliar a situação

### Recursos

A execução da Parte 1 usa o ambiente Python local, espaço para o ZIP e os
artefatos gerados, acesso à fonte oficial para a ingestão e quatro integrantes
com entregas sequenciais. O cenário é acadêmico, com orçamento e equipe
operacional de SOC ainda a definir em qualquer avaliação de adoção.

### Requisitos do projeto

- **Necessidade de negócio.** Descrever sinais e padrões de modo que um analista
  possa revisar o significado e as limitações.
- **Requisito funcional.** Reproduzir a coleta e a análise inicial e documentar
  como obter novamente as entradas das etapas seguintes.
- **Requisito técnico.** Verificar versão e integridade da fonte, registrar
  tratamentos, isolar identificadores da matriz de atributos e preservar o
  teste até a avaliação supervisionada.
- **Requisito de dados.** Manter a semântica dos rótulos. Requerer campos de
  tempo e marca para a análise temporal e registrar a cobertura da fonte.

### Riscos

| Risco | Impacto e ação |
|---|---|
| Repetição de domínio entre partições | Pode inflar o desempenho. A separação por domínio registrável controla esse tipo de repetição. |
| Atributo calculado com informação que só existe depois da previsão | Pode inflar as métricas ou impedir uso no momento da triagem. A análise distingue origem, disponibilidade e possíveis proxies de classe. |
| Viés de seleção e ausência de tempo na UCI 967 | As classes e os domínios refletem a seleção da UCI. A avaliação temporal requer fonte com datas e a aplicabilidade operacional exige uma amostra representativa da fila do SOC. |
| Distribuição restrita do PhishTank | O recorte reúne phishing verificado e online. Um histórico exige coleta compatível com os termos e documentação da cobertura. |
| Conteúdo malicioso e privacidade | URLs e títulos são tratados como dados locais. Resultados agregados evitam expor endereços ou parâmetros desnecessários. |
| Confundir perfis com campanhas atribuídas | Sem confirmação independente, perfis são hipóteses de trabalho para investigação. |

### Análise custo-benefício

O possível ganho é concentrar a revisão humana nos alertas mais relevantes.
O custo inclui coleta, manutenção, computação, revisão de falsos positivos e
tratamento de links maliciosos perdidos. Um teste com fluxo representativo e
uma estimativa do volume de alertas seriam necessários para quantificar o
impacto operacional. A Parte 1 mede qualidade e comparabilidade dos insumos.

## Mineração de dados

A primeira parte estuda distribuições e associações dos sinais de URL e página.
A segunda formula a triagem como classificação binária com phishing como
evento de interesse. A terceira procura perfis a partir dos atributos e
recupera os rótulos apenas na avaliação posterior. A quarta estuda frequência de
marcas e variação temporal quando a cobertura da fonte permitir. O cenário e
as perguntas vêm do tema **Phishing e URLs maliciosas**, nas páginas 9 e 10 de
*Os 20 temas de DevSecOps*.
