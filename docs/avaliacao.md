# Avaliação dos resultados

Enquanto a avaliação feita em [Modelagem dos dados](modelagem.md),
[Modelagem não supervisionada](modelagem-nao-supervisionada.md) e
[Análise temporal e integração](analise-temporal.md) é **técnica**, esta página olha para o
**projeto como um todo**: os resultados atendem aos objetivos de negócio, o processo foi
conduzido corretamente, e o que fazer em seguida.

Os solicitantes do cenário são três: o **analista de triagem do SOC** (Objetivo 1), o
**analista de resposta a incidentes** (Objetivo 2) e o **responsável pela conscientização**
(Objetivo 3). Os critérios de aceite estão em [Critérios de sucesso](criterios-sucesso.md) e
foram escritos na Parte 1, antes dos resultados.

!!! note "De onde vêm os números"
    Cada evidência aponta para um arquivo gerado por código no repositório:
    `data/processed/phiusiil/qualidade.json` (Parte 1, local), `reports/` (Partes 2 a 4) e
    `models/`. Os comandos de reprodução estão no README do repositório
    e em [Implementação](implementacao.md#reproducao-ponta-a-ponta).

## Confronto com os critérios de aceite

| Obj. | Critério de aceite | Situação | Evidência |
|:-:|:---|:---|:---|
| 1 | Contagens dos rótulos na origem, integridade do snapshot, duas classes em cada partição e zero sobreposição de grupos e URLs entre treino e teste | atendido | 235.795 linhas, hashes conferidos; treino 189.866 e teste 45.028, sobreposições iguais a zero (`qualidade.json`, [Preparação](preparacao.md)) |
| 1 | Comparações por classe no treino (comprimento, subdomínios, HTTPS, TLD, `URLSimilarityIndex`) com figuras e tabelas | atendido | notebook 01, figuras 01 a 05, [EDA](analise-exploratoria.md) |
| 1 | Dois experimentos com a mesma divisão, métrica e protocolo, com e sem `URLSimilarityIndex`, etapas aprendidas ajustadas dentro de cada dobra | atendido | Parte 2: 6 modelos × 2 cenários no teste, sem validação cruzada. Parte 4: mesmo protocolo com CV agrupada por domínio, AP 0,9978 sem e 0,9999 com o índice ([Modelagem §7](modelagem.md#com-e-sem-urlsimilarityindex-no-mesmo-protocolo)) |
| 1 | No teste: precisão, revocação, AP contra a prevalência, taxa de FP, limiar definido na validação, matriz de confusão e FP por 1.000 legítimas | parcial | Atendido para o classificador lexical da Parte 4: AP 0,998 contra prevalência 0,405, limiar 0,173, precisão 0,989, revocação 0,991, 7,7 FP por 1.000 legítimas, matriz gravada. Não calculado para o modelo de 62 colunas da Parte 2 (`reports/integracao/classificador_lexical.json`) |
| 2 | Matriz de atributos sem rótulo e correspondência individual com o arquivo de rótulos pelo ID | atendido | `nao_supervisionado.parquet` e `rotulos_nao_supervisionado.parquet` unidos por `record_id` com `validate="one_to_one"` |
| 2 | Para cada grupo: tamanho, atributos que o caracterizam, exemplo seguro ou resumo; ruído quantificado | atendido | `reports/nao_supervisionado/perfil_*.csv`; ruído de 3,9% (DBSCAN em atributos) e 2,1% (n-gramas) em `resumo.json` |
| 2 | Comparação posterior com os rótulos e registro da evidência externa necessária para atribuir campanhas | atendido | `*_vs_rotulo.csv`; K-Means ARI 0,015, DBSCAN ARI 0,250; [Modelagem não supervisionada](modelagem-nao-supervisionada.md) declara que grupos não provam campanha |
| 3 | Origem dos snapshots, data de coleta, campos de tempo, fuso e proporção com marca | atendido | snapshot de 19/12/2026, SHA-256 `c8af86ac…`, `submission_time` em UTC, 9,1% com marca (`reports/temporal/qualidade_phishtank.json`) |
| 3 | Contagens por marca em pelo menos duas janelas comparáveis, com deduplicação explícita por `phish_id` | atendido | 6 meses completos (jun a nov/2026), uma linha por `phish_id` (`reports/temporal/ranking_marcas.csv`) |
| 3 | Período coberto, marcas ausentes ou desconhecidas e viés do feed | atendido | 28/05/2013 a 19/12/2026; 37.786 `Other`; viés de sobrevivência e cobertura de 12% a 41% por mês ([Análise temporal](analise-temporal.md#cobertura-e-vies-do-feed)) |
| Tema | Divisão treino/teste que respeite o tempo (regra de ouro do supervisionado) | não atendido | A PhiUSIIL não tem data por linha. A única leitura temporal possível foi a revocação por mês no PhishTank: 96% a 99% ([Análise temporal](analise-temporal.md#classificador-lexical-aplicado-ao-feed-parte-2)) |
| Tema | Explicar a acurácia ligada a `URLSimilarityIndex` | atendido | 7 de 61 atributos separam sozinhos com AUC ≥ 0,95; sem `https` e caminho a revocação cai de 99% para 60% (`reports/integracao/auc_atributos_isolados.csv`, [Modelagem §8](modelagem.md#8-leitura-critica-dos-resultados-supervisionados-parte-4)) |

**Leitura consolidada.** Dos 10 critérios de aceite dos três objetivos, **9 foram atendidos e
1 parcialmente**; o requisito temporal do tema não foi atendido por falta de dado. Para o
negócio:

- **Triagem (Objetivo 1):** os sinais lexicais separam phishing de legítimo na PhiUSIIL com AP
  de 0,998 e 7,7 alertas falsos por 1.000 URLs legítimas. Esse número **não vale para o
  tráfego real**: a base tem legítimas só no formato `https` sem caminho, e o modelo aprendeu
  esse formato. Uma URL legítima com caminho, comum no dia a dia, tende a virar alerta.
- **Campanhas (Objetivo 2):** os agrupamentos descrevem perfis de formato de URL (URLs longas
  com consulta, IPFS, cadeias repetidas). Eles servem para orientar a investigação, mas não
  atribuem campanhas.
- **Conscientização (Objetivo 3):** dentro da cobertura do snapshot, **Allegro** lidera os 6
  meses, seguida por **Amazon.com**, **Internal Revenue Service** e **Facebook**. As denúncias
  se concentram em dias úteis (79,6%), com pico na sexta. É um retrato descritivo de um
  snapshot, não uma série histórica.

### Critérios não atendidos

| Critério | Causa | Natureza |
|:---|:---|:---|
| Métricas completas do Objetivo 1 para o modelo de 62 colunas da Parte 2 | O treino avaliou só no limiar 0,5, sem validação no treino, AP, FP por 1.000 nem matriz gravada | decisão de condução |
| Divisão que respeite o tempo | A PhiUSIIL não tem data de captura; o PhishTank só tem phishing | dado indisponível |
| Comparação de marcas entre períodos com mais de um snapshot | Um único snapshot; o limite do feed (75 requisições a cada 3 dias, sem chave) estava esgotado no dia da coleta | dado indisponível / restrição técnica |

O que destravaria cada um, e de quem depende:

- **Métricas do modelo de 62 colunas:** aplicar a ele o protocolo de `src/model/lexical.py`
  (CV agrupada, limiar na validação, `ponto_operacao`). O código está pronto; depende da equipe
  da Parte 2 decidir se o modelo de 62 colunas continua no escopo, já que ele não se aplica a
  URLs novas.
- **Avaliação temporal:** uma fonte com data de captura para URLs legítimas **e** de phishing,
  com legítimas que tenham caminho. Depende de dado externo ao projeto.
- **Comparação entre snapshots:** coletar o feed periodicamente com a chave de API prevista
  pelo PhishTank (`uv run invoke phishtank --novo`, uma requisição por coleta). Depende de
  cadastro no serviço e de tempo de calendário.

## Revisão do processo

- **O que funcionou**
    - O **contrato de dados** da Parte 1 (`record_id`, `domain_group`, perfis de atributos,
      `build_preprocessor`, `parse_url`) foi reaproveitado sem mudança pelas Partes 3 e 4. O
      mesmo código calcula atributos para a PhiUSIIL, para o PhishTank e para o app.
    - **Reprodutibilidade:** snapshots com SHA-256 e manifesto, semente fixa. O K-Means
      reajustado na Parte 4 reproduziu os grupos da Parte 3 exatamente (230.311 e 4.584).
    - **Regras explícitas** antes do resultado: critérios escritos na Parte 1, limiar escolhido
      na validação, deduplicação e normalização de marcas descritas no código e testadas.
    - **Segurança:** URLs tratadas só como texto; o feed com URLs ativas não é versionado;
      documentação e figuras só com agregados; o teste do app bloqueia rede.
- **O que atrasou**
    - **Dependência externa:** a coleta automatizada do PhishTank recebeu HTTP 429 (limite
      esgotado por consultas anteriores) e precisou de um download manual em outra rede.
    - **Integração tardia das partes:** as Partes 2 e 3 chegaram por *merge* na mesma branch,
      e a Parte 4 começou auditando o que já existia em vez de construir sobre um estado
      verificado.
- **O que foi esquecido** — achados da auditoria da Parte 2 e o que a Parte 4 fez com cada um:

| # | Achado | Tratamento na Parte 4 |
|:-:|:---|:---|
| P2.1 | Resultados de ~100% também sem `URLSimilarityIndex`, lidos como prova de generalização | explicado com a AUC de cada atributo isolado ([Modelagem §8](modelagem.md#8-leitura-critica-dos-resultados-supervisionados-parte-4)) |
| P2.2 | Treino com todas as colunas numéricas, fora dos perfis do contrato | classificador lexical usa o perfil `sem_similaridade` e o `build_preprocessor` |
| P2.3 | AP ≈ 0,998 mesmo no perfil lexical, sem explicação | variantes sem `https`/caminho e só host quantificam o artefato |
| P2.4 | Métricas exigidas pelo Objetivo 1 não calculadas | calculadas para o classificador lexical; registrado como parcial |
| P2.5 | Documentação cita XGBoost; rodou `HistGradientBoostingClassifier` | nota em [Modelagem](modelagem.md) |
| P2.6 | Junção de rótulos por posição, não por `record_id` | código da Parte 4 une por `record_id` com `validate`; `treinamento.py` mantido |
| P2.7 | App sem interface, com resposta "phishing 1,0" para qualquer entrada | substituído pelo app Streamlit lexical, com testes |
| P2.8 | Páginas de modelagem, avaliação e implementação incompletas ou trocadas | páginas completadas e reescritas |
| P2.9 | `ruff` falhando; sem testes para o treino | lint e formato corrigidos sem mudar a lógica; `treinamento.py` segue sem testes |

??? note "Perguntas desta revisão"
    - **Alguma conclusão se apoia em dado não conferido?** O resultado de ~100% da Parte 2 era
      verdadeiro na base, mas a conclusão sobre generalização não. A Parte 4 registra o
      artefato em vez de comemorá-lo.
    - **As decisões ficaram registradas?** Sim: perfis no contrato, regras do Objetivo 3 no
      cabeçalho de `src/model/temporal.py`, limiar e protocolo em `src/model/lexical.py`.
    - **Alguém de fora reproduz?** O fluxo `uv sync --locked` → `invoke ingestao preparacao` →
      `invoke parte4` reproduz tudo a partir dos snapshots; os testes rodam sem rede.
    - **Dados pessoais e sigilosos?** URLs podem conter e-mails ou tokens em parâmetros. Nenhuma
      URL bruta aparece em documentação, figura ou relatório versionado.

## Próximas etapas

!!! info "Decisão: iterar"
    - [ ] **Implantar**
    - [x] **Iterar** — voltar ao **entendimento e à coleta de dados** antes de qualquer uso
      operacional do classificador
    - [ ] **Encerrar**

    O ranking de marcas (Objetivo 3) e os perfis da Parte 3 podem ser usados como estão, como
    material descritivo. O classificador **não** deve bloquear URLs: a precisão em tráfego
    real é desconhecida, e o artefato `https`/caminho indica que legítimas com caminho viram
    alerta. O app fica entregue como **protótipo de triagem**, com essas ressalvas na própria
    tela ([Implementação](implementacao.md)).

| Ação | Responsável | Prazo |
|:---|:---|:---|
| Obter URLs legítimas com caminho e data de captura e reavaliar o classificador lexical (precisão em tráfego real) | equipe do projeto | próxima iteração |
| Coletar snapshots periódicos do PhishTank com chave de API para comparar períodos | Parte 4 | mensal, após o cadastro |
| Decidir se o modelo de 62 colunas continua no escopo; se sim, aplicar o protocolo de validação da Parte 4 | Parte 2 | próxima iteração |
| Testes automatizados para `src/model/treinamento.py` | Parte 2 | próxima iteração |
