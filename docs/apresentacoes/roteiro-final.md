# Apresentação final · roteiro

Roteiro de 10 a 12 minutos para apresentar o projeto a partir do repositório. A entrega
formal é o link do repositório; o [README](https://github.com/edsoncesarDev/aprendizado_de_maquina)
resume os resultados, e este roteiro organiza a fala. Todos os números saem das páginas
citadas em cada bloco.

## 1. Problema e perguntas (1 min)

- Colaboradores recebem links o tempo todo; listas de bloqueio não pegam golpes novos.
- Três perguntas do tema: que sinais separam phishing de legítimo, que padrões de campanha
  existem e que marcas são imitadas ao longo do tempo.
- Três solicitantes: triagem do SOC, resposta a incidentes e conscientização.
  [Entendimento do negócio](../entendimento-negocio.md) · [Critérios](../criterios-sucesso.md)

## 2. Dados e cuidados (1,5 min)

- PhiUSIIL: 235.795 URLs rotuladas, sem data nem marca. Divisão por domínio registrável:
  189.866 no treino e 45.028 no teste, sem domínio repetido entre os dois.
- PhishTank: 41.567 casos verificados e online, de 19/12/2026, com data de denúncia e marca.
- URLs só como texto; nada de URL bruta em figura ou documento; snapshots com SHA-256.
  [Fonte dos dados](../fonte-dados.md) · [Preparação](../preparacao.md)

## 3. O achado que muda a leitura (1,5 min)

- Na PhiUSIIL, **100% das legítimas usam `https` e nenhuma tem caminho**: parecem páginas
  iniciais de sites.
- Por isso os modelos chegam a ~100%, com e sem `URLSimilarityIndex`: 7 de 61 atributos
  separam as classes sozinhos (AUC ≥ 0,95), quase todos da página HTML.
- Figura: [EDA, estrutura e HTTPS](../analise-exploratoria.md) · tabela da
  [Modelagem §8](../modelagem.md#8-leitura-critica-dos-resultados-supervisionados-parte-4)

## 4. Objetivo 1 · classificação (2 min)

- Parte 2: 6 algoritmos × 2 cenários, F1 de 0,994 a 1,0 no teste.
- Parte 4: classificador **só com o texto da URL**, aplicável a links novos. CV agrupada por
  domínio, limiar de 0,173 escolhido na validação: AP 0,998 contra prevalência de 0,405 e
  7,7 FP por 1.000 legítimas no teste.
- Sem `https` e sem caminho, a revocação cai de 99% para 60%: boa parte do acerto é o formato
  das legítimas da base. [Modelagem §7](../modelagem.md#7-classificador-lexical-da-parte-4)

## 5. Objetivo 2 · padrões (1 min)

- K-Means separa URLs longas com consulta (4.584, todas phishing); DBSCAN em n-gramas acha
  IPFS e cadeias repetidas.
- Grupos descrevem formato, não campanha (ARI de 0,015 a 0,250 com os rótulos).
  [Modelagem não supervisionada](../modelagem-nao-supervisionada.md)

## 6. Objetivo 3 · marcas no tempo (2 min)

- Figura 09: Allegro lidera os 6 meses (25% a 53% das denúncias com marca); Amazon.com, IRS
  e Facebook alternam em 2º e 3º.
- Figura 11: dias úteis somam 79,6% das denúncias, pico na sexta, 18h–20h UTC.
- Figura 12: verificação em 10 a 13 minutos na mediana.
- Ressalvas: um snapshot só, viés de sobrevivência, marca informada em 12% a 41% por mês.
  [Análise temporal](../analise-temporal.md)

## 7. Integração e tempo (1 min)

- Figura 13: o classificador da PhiUSIIL detecta 96% a 99% do phishing do PhishTank por mês;
  o que escapa está no formato `https` sem caminho (93% de detecção contra 100% nos demais).
- Figura 14: PSI acima de 1 em TLD e caminho. O phishing recente usa mais `https` (84,8%)
  que o da base (49,4%).

## 8. Demonstração do app (1 min)

- `uv run invoke app`: digitar uma URL fictícia (`hxxps[://]login-conta[.]exemplo[.]test/...`
  sem neutralização no campo), mostrar escore, limiar, grupo e ressalvas; abrir a aba de
  marcas por mês. Reforçar que o app não acessa o endereço.
  [Implementação](../implementacao.md)

## 9. Avaliação e decisão (1 min)

- 9 de 10 critérios atendidos e 1 parcial (métricas completas só para o classificador lexical).
- Requisito temporal do tema não atendido: a PhiUSIIL não tem data.
- **Decisão: iterar.** Próximo passo: legítimas com caminho e data de captura, e coletas
  periódicas do PhishTank. [Avaliação](../avaliacao.md)

## 10. Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Por que não usar o modelo de 99,99%? | Ele usa atributos da página, que exigem abrir o link, e aprende o formato das legítimas da base. |
| O ranking de marcas é confiável? | Para as primeiras posições, dentro do snapshot. Volumes entre meses não são comparáveis. |
| Como o projeto respeita o tempo? | Não respeita na PhiUSIIL, que não tem data; a leitura temporal é a revocação mensal no PhishTank. |
| Os dados podem ser publicados? | O projeto publica só agregados; os snapshots ficam locais com hash. |
