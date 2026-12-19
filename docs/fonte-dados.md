# Fonte de dados

O tema **Phishing e URLs maliciosas**, nas páginas 9 e 10 do PDF acadêmico,
indica três bases. A PhiUSIIL é a fonte principal desta entrega. A UCI 327
foi consultada para confirmar seus atributos ordinais. O PhishTank fica como
fonte para a etapa temporal.

## Origem e extração vigente

A **PhiUSIIL Phishing URL (Website)**, UCI 967, foi doada à UCI em março de 2024
por Arvind Prasad e Shalini Chandra. Use a atribuição original e a licença
CC BY 4.0 ao reutilizar o conjunto e seus derivados. Os autores também
publicaram o artigo que descreve o método de similaridade. A data de doação
informa quando a publicação foi cadastrada. O período de captura de cada
observação não vem no CSV. [Ficha da UCI](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) · [Artigo](https://doi.org/10.1016/j.cose.2023.103545) · [Licença CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

O snapshot de trabalho é a cópia oficial obtida em **10/12/2026**, com
15.376.007 bytes no ZIP. O CSV tem um cabeçalho, codificação UTF-8 com BOM e
campos separados por vírgula. As 235.795 linhas contêm 100.945 registros
rotulados como phishing (`0`) e 134.850 como legítimos (`1`). O CSV tem 56
colunas físicas. A contagem de 54 atributos da ficha da UCI é compatível com
excluir `FILENAME` (outro) e `label` (alvo) das 56 entradas da tabela de
variáveis. [ZIP oficial UCI 967](https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip)

| Arquivo em `data/raw/phiusiil/` | Tamanho em bytes | SHA-256 |
|---|---:|---|
| `phiusiil.zip` | 15.376.007 | `0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a` |
| `PhiUSIIL_Phishing_URL_Dataset.csv` | 56.854.345 | `a236549cd369cd80bd478ff8e1779cbf44c58d5c3f79f7a51a1adbed7d06d1c6` |

O `manifesto.json` registra fonte, autoria, licença, data UTC da materialização,
DOI, formato, tamanhos e hashes. O hash do ZIP identifica a versão local. A UCI
publica um pacote único. A divisão em treino e teste é produzida no projeto.

## Grão e fluxo

Cada linha representa uma observação de URL e sua página correspondente. A
tabela é achatada, com texto identificador, atributos lexicais de URL ou
domínio, atributos extraídos da página, escores derivados e rótulo. Contagens
de linhas e de classe são somáveis em partições disjuntas. Somas de taxas e de
escores não descrevem o conjunto de forma interpretável.

```mermaid
flowchart LR
    UCI["UCI 967 · ZIP oficial"] --> Raw["data/raw/phiusiil · ZIP, CSV e manifesto"]
    Raw --> Processed["data/processed/phiusiil · tabelas em Parquet"]
    Processed --> EDA["Notebook do objetivo 1 · treino"]
    EDA --> Aggregates["data/processed/eda · tabelas agregadas"]
    EDA --> Figures["reports/figures · gráficos"]
```

O módulo `src/data/ingestao.py` valida os hashes e materializa uma cópia
imutável. O [contrato da preparação](preparacao.md) descreve a próxima
camada e o [mapa da análise](analise-exploratoria.md) descreve o notebook.

## Fontes complementares

### UCI 327 · Phishing Websites

A UCI cita Rami Mohammad e Lee McCluskey. O documento de atributos também
credita Fadi Thabtah. A ficha indica licença CC BY 4.0. Em **10/12/2026** foi
obtido o pacote oficial de 1.011.184 bytes. A cópia local fica em
`data/external/uci-327/phishing-websites.zip`. O fluxo principal usa
exclusivamente o snapshot UCI 967. [Ficha da UCI](https://archive.ics.uci.edu/dataset/327/phishing+websites) · [ZIP oficial UCI 327](https://archive.ics.uci.edu/static/public/327/phishing+websites.zip) · [DOI](https://doi.org/10.24432/C51W2X)

| Arquivo | Verificação local | SHA-256 |
|---|---|---|
| `phishing-websites.zip` | ZIP com dois ARFFs e um DOCX | `514f582cb44cba17251baf1d59f64cddff16efa2b644d091ce8d2a1e8d492940` |
| `Training Dataset.arff` | 11.055 registros, 30 atributos e alvo `Result`. Ausência ARFF `?` não encontrada. Há 4.898 ocorrências de `-1` e 6.157 de `1`. | `3bcf93b1612306537ee2737751f1bac185b2a77886ab376644c3bf0c7f7cb3e6` |
| `.old.arff` | 2.456 registros e 31 colunas em arquivo separado do ARFF principal | `18841a0b7f3bd1e63e2897dca7ae7e75c6ed9ebcc1d9925cbbb3964754c19b51` |
| `Phishing Websites Features.docx` | Descreve as regras de derivação dos atributos | `f6f9326f45659a7b5ef947fa744cec2c379dbea17de56d34436312407faca43c` |

O dicionário em `references/dicionario-de-dados.md` diferencia as regras do
DOCX, a codificação física do ARFF e os rótulos da base principal.

### PhishTank · feed `online-valid`

O Cisco Talos opera o feed de phishing verificado e ainda ativo. O CSV
documentado inclui `phish_id`, `url`, `phish_detail_url`, `submission_time`,
`verified`, `verification_time`, `online` e `target`. As datas ISO 8601
representam denúncia e verificação. `target` representa a organização ou
marca imitada quando conhecida. O volume varia com a atualização horária e a
cobertura depende do que é submetido, verificado e permanece ativo. O feed
contém só phishing. Para classificação binária, uma fonte legítima externa
introduziria diferenças de origem, método e período de coleta a avaliar.
[Documentação para desenvolvedores](https://phishtank.org/developer_info.php)

**Snapshot da Parte 4.** Um snapshot do `online-valid.csv` foi obtido em **19/12/2026**. A
coleta automatizada fez uma requisição, com `User-Agent` descritivo e sem chave, e recebeu
HTTP 429: o limite do serviço para clientes sem chave (75 requisições a cada 3 dias, pelos
cabeçalhos `X-Request-Limit` e `X-Request-Limit-Interval`) estava esgotado. Não houve nova
tentativa. O arquivo foi baixado pelo integrante da Parte 4 no endereço oficial, a partir de
outra rede, e importado sem rede por `uv run invoke phishtank --arquivo`.

| Arquivo em `data/external/phishtank/2026-12-19/` | Tamanho em bytes | SHA-256 |
|---|---:|---|
| `online-valid.csv` | 7.983.606 | `c8af86acc169fa30c4bdf05d50827b9a98b0ca2bad93f2eb6b399815950555e8` |

O `manifesto.json` registra fonte, modo de obtenção, horário do download (21:18 UTC) e da
importação, tamanho e hash. A pasta está no `.gitignore`: o feed contém URLs maliciosas
ativas e tem termos próprios. Só agregados sem URL são versionados, em `reports/temporal/` e
`reports/integracao/`. O relatório de qualidade e o período coberto estão em
[Análise temporal e integração](analise-temporal.md#o-snapshot-do-phishtank).

**Termos de uso** (leitura de 19/12/2026 de [phishtank.org/terms.php](https://phishtank.org/terms.php)):

- o serviço é operado pelo Cisco Talos; a página remete ao contrato de licença da Cisco e
  mantém o texto arquivado dos termos da OpenDNS;
- os termos separam **dados** (o que a API e os arquivos entregam), disponíveis inclusive para
  uso comercial sem custo, de **conteúdo** do site, com licença pessoal e não comercial;
- não há regra explícita sobre redistribuir os dados. Por cautela, o projeto não redistribui
  as URLs e publica só contagens e proporções;
- automação só dentro do uso aceitável da API, sem carga desproporcional à infraestrutura. A
  documentação para desenvolvedores prevê uma chave por aplicação para coletas periódicas;
- os dados não têm garantia de precisão ou completude, e o serviço é fornecido "como está".

Para novas coletas, use `uv run invoke phishtank --novo` (uma requisição, recusada se já
houver snapshot no mesmo dia UTC), de preferência com a chave de aplicação, guardada fora do
repositório. Leia as URLs só como texto local, valide horários e quantifique marcas ausentes
antes de comparar períodos. [Termos gerais da Cisco](https://www.cisco.com/c/en/us/about/legal/cloud-and-software/end_user_license_agreement.html)

## Reprodução

```bash
uv run invoke ingestao
uv run invoke preparacao
uv run invoke phishtank
```

Quando já houver uma cópia oficial do ZIP, use
`uv run invoke ingestao --arquivo /caminho/do/zip`. A rotina também verifica
um snapshot materializado em reexecuções. O CSV original continua na camada
bruta, e os dados tratados são gerados na camada processada.
