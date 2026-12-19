# Análise temporal, marcas e integração

Esta página reúne a parte técnica da **Parte 4**: o Objetivo 3 (marcas imitadas ao longo do
tempo) e a integração das Partes 1 a 3 com o único eixo temporal disponível, o feed
PhishTank. A avaliação do projeto inteiro fica em [Avaliação dos resultados](avaliacao.md).

!!! note "De onde vêm os números"
    Todos os valores desta página saem de arquivos gerados por código e versionados:
    `reports/temporal/*.csv|json` (`uv run invoke temporal`), `reports/integracao/*.csv|json`
    (`uv run invoke lexical integracao`) e as figuras 09 a 14 em `docs/imagens/`. O notebook
    `notebooks/02-obj3-marcas-tempo.ipynb` executa as mesmas funções de
    `src/model/temporal.py` e `src/model/integracao.py`.

## O snapshot do PhishTank

| Item | Valor | Evidência |
|---|---|---|
| Fonte | `online-valid.csv`, endereço oficial do PhishTank (Cisco Talos) | `manifesto.json` local |
| Obtenção | arquivo baixado em 19/12/2026 às 21:18 UTC e importado sem rede por `invoke phishtank --arquivo` | `manifesto.json` (`original_modified_utc`) |
| Integridade | 7.983.606 bytes, SHA-256 `c8af86ac…950555e8` | `reports/temporal/qualidade_phishtank.json` |
| Linhas | 41.567, sem `phish_id` repetido e sem campo vazio | idem |
| Período de `submission_time` | 28/05/2013 a 19/12/2026, em UTC | idem |
| `verified` e `online` | `yes` em 100% das linhas | idem |
| Marca informada (`target` diferente de `Other`) | 3.781 linhas (9,1%), 83 marcas distintas | idem |

A coleta automatizada fez **uma** requisição e recebeu HTTP 429: o limite do serviço para
clientes sem chave estava esgotado. Por regra do projeto ela não tentou de novo. O arquivo
foi baixado pelo integrante da Parte 4 no navegador, a partir de outra rede, e importado pelo
mesmo código, que confere o cabeçalho e grava tamanho e hash.

### Regras de tratamento

- **Deduplicação:** uma linha por `phish_id`; havendo repetição, fica a denúncia mais antiga.
  Neste snapshot não houve repetição.
- **Fuso:** UTC, como publicado no feed.
- **Janela:** mês de calendário de `submission_time`. Só entram meses completos, anteriores ao
  mês do snapshot. A análise usa os **6 meses de junho a novembro de 2026**. Dezembro tem 19
  dias e fica fora.
- **Marca:** `target` com entidades HTML decodificadas (`AT&amp;T` → `AT&T`), UTF-8 codificado
  duas vezes consertado (`SociÃ©tÃ©` → `Société`), espaços normalizados e união sem diferença
  de maiúsculas. `Other` e vazio formam `(sem marca)`, sempre fora do ranking. Neste snapshot
  nenhuma marca precisou de união por caixa (`reports/temporal/marcas_unidas.csv` vazio).

### Cobertura e viés do feed

O feed guarda só phishing **verificado e ainda online** no instante da coleta. Casos já
derrubados saem do arquivo, então os meses antigos ficam sub-representados (viés de
sobrevivência). A marca também é informada com frequência muito diferente entre meses:

| Mês | Denúncias | Com marca | Fração com marca |
|---|---:|---:|---:|
| 2026-06 | 522 | 63 | 12,1% |
| 2026-07 | 451 | 80 | 17,7% |
| 2026-08 | 405 | 80 | 19,8% |
| 2026-09 | 217 | 66 | 30,4% |
| 2026-10 | 443 | 146 | 33,0% |
| 2026-11 | 1.434 | 581 | 40,5% |
| 2026-12 (parcial) | 2.561 | 1.087 | 42,4% |

Fonte: `reports/temporal/cobertura_por_janela.csv`. Os 6 meses comparáveis somam 3.472
denúncias, 8,4% do snapshot, com 29,3% de marca informada. O ano com mais linhas é 2024
(15.011), com só 2,9% de marca. Por isso o ranking compara **participações entre denúncias
com marca**, e não volumes absolutos entre meses.

## Quais marcas são mais imitadas?

![Participação das marcas por mês](imagens/09-ranking-marcas.png)

| Mês | 1ª | 2ª | 3ª |
|---|---|---|---|
| 2026-06 | Allegro, 25,4% (16) | Amazon.com, 11,1% (7) | Internal Revenue Service, 9,5% (6) |
| 2026-07 | Allegro, 36,2% (29) | Facebook, 12,5% (10) | Amazon.com, 11,2% (9) |
| 2026-08 | Allegro, 22,5% (18) | Internal Revenue Service, 18,8% (15) | Amazon.com, 12,5% (10) |
| 2026-09 | Allegro, 28,8% (19) | Amazon.com, 13,6% (9) | Facebook, 13,6% (9) |
| 2026-10 | Allegro, 37,0% (54) | Internal Revenue Service, 12,3% (18) | Amazon.com, 7,5% (11) |
| 2026-11 | Allegro, 53,4% (310) | Amazon.com, 11,0% (64) | Comcast, 6,2% (36) |

Fonte: `reports/temporal/ranking_marcas.csv` (top 10 por mês; empates em ordem alfabética).

- **Allegro** (comércio eletrônico polonês) lidera os 6 meses, e sua participação sobe de 25%
  para 53% em novembro.
- **Amazon.com**, **Internal Revenue Service** e **Facebook** alternam nas posições 2 e 3.
- Até outubro, cada mês tem de 63 a 146 denúncias com marca. Um ou dois casos mudam posições
  da 4ª em diante: só as primeiras colocações são estáveis.

![Evolução das cinco marcas mais frequentes](imagens/10-evolucao-marcas.png)

O salto de novembro (Allegro de 54 para 310 denúncias) acompanha o aumento geral de denúncias
e de marca informada no feed. Ele pode ser uma campanha, mas também efeito da sobrevivência dos
casos recentes. Um único snapshot não separa as duas coisas.

## Em que dia e hora chegam as denúncias?

![Denúncias por dia da semana e hora UTC](imagens/11-sazonalidade.png)

Nos 6 meses, sexta (17,9%) e segunda (17,5%) concentram mais denúncias; sábado (10,3%) e
domingo (10,1%), menos. Os dias úteis somam 79,6%. Por hora, o pico fica entre 18h e 20h UTC
(15h a 17h em Brasília) e o vale entre 0h e 5h UTC. Fonte:
`reports/temporal/sazonalidade_semana_hora.csv`. A medida é a hora da **denúncia** ao
PhishTank, ligada à rotina de quem denuncia, e não a hora em que a vítima recebe a mensagem.

## Quanto tempo leva a verificação?

![Tempo entre denúncia e verificação](imagens/12-tempo-verificacao.png)

A mediana fica entre 10 e 13 minutos em 5 dos 6 meses; julho foi a exceção, com 1,1 hora. A
cauda é longa: o percentil 90 vai de 0,9 hora (junho) a 34,8 horas (setembro). Nenhum caso tem
verificação anterior à denúncia. Fonte: `reports/temporal/tempo_verificacao.csv`. Casos nunca
verificados não estão no feed, então esse tempo é o dos casos que a comunidade confirmou.

## Integração com as Partes 1 a 3

### Atributos do feed (Parte 1)

As URLs do feed passaram pelas mesmas funções do contrato (`parse_url` e `lexical_features`),
só como texto. 20 das 41.567 não são interpretáveis como URL HTTP(S) com host válido e ficam
fora das tabelas abaixo; nos 6 meses sobram 3.469. Fonte:
`reports/integracao/resumo_integracao.json`.

### Classificador lexical aplicado ao feed (Parte 2)

O modelo da Parte 2 usa atributos da página e não se aplica a uma URL nova (ver
[Modelagem](modelagem.md#7-classificador-lexical-da-parte-4)). O classificador lexical da
Parte 4 foi treinado só no treino da PhiUSIIL, com o limiar escolhido na validação, e aplicado
a cada mês do feed. Como o feed só tem phishing, a taxa de detecção é **revocação**; não há
como medir precisão nem falsos positivos aqui.

![Taxa de detecção por mês](imagens/13-deteccao-por-janela.png)

| Variante | Detecção nos 6 meses | Faixa mensal |
|---|---:|---|
| Perfil lexical do contrato (modelo do app) | 97,3% | 96,2% a 98,9% |
| Sem `https` e sem tamanho do caminho | 77,8% | 73,8% a 80,5% |
| Só atributos do host | 51,8% | 36,9% a 56,3% |

Fonte: `reports/integracao/deteccao_por_janela.csv`. A detecção do modelo principal é alta e
estável no tempo, mas **o artefato da PhiUSIIL a infla**: lá, toda URL legítima usa `https` e
não tem caminho, então qualquer URL fora desse formato recebe escore alto. Por estrutura:

| Esquema | Caminho | Fração do feed | Detecção |
|---|---|---:|---:|
| http | com caminho | 3,3% | 100% |
| http | sem caminho | 11,9% | 100% |
| https | com caminho | 44,0% | 100% |
| https | sem caminho | 40,8% | 93,3% |

Fonte: `reports/integracao/deteccao_por_estrutura.csv`. Todo phishing com `http` ou com
caminho é detectado. O que escapa está no formato das legítimas da base (`https` sem
caminho). O modelo aprendeu o formato das legítimas da PhiUSIIL tanto quanto o phishing.

### K-Means da Parte 3 aplicado ao feed

O K-Means foi reajustado na matriz não supervisionada com o K (2) e a semente (42) da Parte 3
e reproduziu os mesmos grupos: 230.311 e 4.584 URLs (`models/kmeans_lexical.joblib`). No
feed, 4,9% das URLs caem no grupo das URLs longas com consulta, perto dos 4,6% do phishing da
PhiUSIIL (4.584 de 100.045). Por marca, a fração nesse grupo vai de 0% (Comcast, Adobe,
Netflix) e 0,9% (Allegro) a 16,9% (Internal Revenue Service). Fonte:
`reports/integracao/kmeans_por_janela.csv` e `kmeans_por_marca.csv`. O agrupamento com K=2
separa só um perfil raro: ele não distingue campanhas por marca.

### Desvio de distribuição (PSI)

O PSI compara a distribuição de cada atributo no treino da PhiUSIIL com cada mês do feed
(código adaptado do repositório do professor em `src/deployment/monitoramento.py`).

![PSI por atributo e mês](imagens/14-psi-por-janela.png)

Contra o **treino completo**, `url_tld` (1,71 a 2,89) e `url_path_chars` (1,03 a 2,22) mudam
muito em todos os meses. `url_chars`, `url_digits`, `url_letters` e `url_host_chars` também
passam de 0,25 em todos os meses. Contra o **treino só de phishing**, que isola o efeito
de o feed não ter legítimas, `url_tld` (1,21 a 2,25) e `url_scheme_is_https` (0,38 a 0,85)
seguem em mudança: 84,8% das URLs do feed usam `https`, contra 49,4% do phishing da
PhiUSIIL. Fonte: `reports/integracao/psi_por_janela.csv` e `resumo_integracao.json`.

O phishing recente difere do phishing da base de treino em TLD e em uso de `https`. Mesmo
assim o modelo ainda detecta 96% a 99% por mês, porque o critério que ele aprendeu (fora do
formato `https` sem caminho = suspeito) continua valendo para a maior parte do feed.

## Limites

- Um único snapshot: o eixo é a data de denúncia de casos que sobreviveram até a coleta. A
  comparação entre meses é descritiva desse recorte.
- `target` é informado em 12% a 41% das denúncias por mês; marcas pouco frequentes mudam de
  posição com um ou dois casos.
- O feed não tem legítimas. A taxa de detecção mede só revocação, e a combinação com uma fonte
  legítima externa introduziria diferenças de origem e método.
- Os horários são de denúncia e verificação no PhishTank, não de início de campanha.
