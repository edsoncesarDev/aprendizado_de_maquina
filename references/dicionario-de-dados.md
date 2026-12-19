# Dicionário de dados sobre Phishing e URLs maliciosas

O grão da PhiUSIIL é uma URL e sua página associada. O CSV do snapshot UCI 967
contém 56 colunas. O catálogo declara 54 atributos e exibe 56 linhas na tabela de
variáveis. No arquivo, 54 colunas sobram ao descontar `FILENAME` e `label`,
incluindo `URL`, `Domain` e `Title`. Essa contagem concilia as dimensões
publicadas, independentemente das colunas que o projeto utiliza para modelagem.
O catálogo fornece nomes e tipos com descrições em branco. Neste dicionário,
“inferido” indica leitura do nome da coluna ou de sua faixa no CSV. Os
exemplos são ilustrativos e grafias como `Degits` e `Spacial` são da fonte.
[UCI 967](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset)
· [Prasad e Chandra, 2024](https://doi.org/10.1016/j.cose.2023.103545)

## PhiUSIIL na origem

Todos os campos abaixo vêm de `PhiUSIIL_Phishing_URL_Dataset.csv`. A leitura
tipada do snapshot tem cinco colunas de texto, dez de números reais e 41 de
inteiros. Binárias usam inteiro 0/1.
Contagens permanecem discretas mesmo quando seus valores observados são
somente 0 e 1. Os exemplos de endereço usam `.test` ou estão neutralizados.
Os originais ficam no snapshot local em `data/raw/phiusiil/`.

### Identificação e URL

| Campo | Tipo conceitual e físico | Definição e proveniência | Exemplo seguro | Relevância e transformação | Risco metodológico |
|---|---|---|---|---|---|
| `FILENAME` | Identificador nominal, texto | Nome de arquivo associado pelos fornecedores. | `amostra.txt` | Campo de auditoria. A UCI orienta ignorá-lo como atributo. | Pode revelar a origem ou a ordem de coleta. |
| `URL` | Texto | Endereço observado. | `hxxps[://]exemplo[.]test/ajuda` | Campo de auditoria, deduplicação e fonte dos atributos léxicos derivados. | Alta cardinalidade, repetição, parâmetros sensíveis e endereço potencialmente perigoso. |
| `URLLength` | Discreta, inteiro | Comprimento de URL fornecido pela UCI. Unidade nominal em caracteres. | `32` | EDA original. O contrato recalcula `url_chars` a partir do texto. | A regra exata da origem difere da contagem direta em parte da amostra. |
| `Domain` | Nominal, texto | Domínio publicado para o registro. | `exemplo.test` | Campo de auditoria. O grupo é derivado do host analisado da URL. | Alta cardinalidade, portas e diferenças de extração do host. |
| `DomainLength` | Discreta, inteiro | Comprimento do domínio fornecido pela origem. | `12` | EDA original. O contrato usa `url_host_chars` após análise da URL. | Normalização e representação do domínio influenciam a medida. |
| `IsDomainIP` | Binária, inteiro | Indica domínio representado por endereço IP. | `1` | Comparação estrutural. O contrato recalcula `url_host_is_ip`. | Formas não canônicas podem divergir entre regras de análise. |
| `TLD` | Nominal, texto | Rótulo de nível superior publicado pela origem, inferido. | `test` | EDA por sufixo. O contrato supervisionado recalcula `url_tld`. | Um TLD simples difere de um sufixo público composto. Frequência amostral pode virar atalho. |
| `URLSimilarityIndex` | Contínua, real | Índice de similaridade visual proposto pelos autores. A tabela UCI o lista como inteiro, mas o CSV contém decimais. A referência exata aplicada a cada linha não foi confirmada. | `98.5` | EDA e acréscimo isolado na configuração supervisionada de comparação. | Separação quase perfeita pode refletir referência contaminada, rótulo indireto ou metodologia de coleta. A associação observada sozinha não estabelece a causa. |
| `CharContinuationRate` | Contínua, real | Taxa derivada de continuidade de caracteres. A tabela UCI diz inteiro, mas o CSV contém decimais. Fórmula não confirmada. | `0.63` | Auditoria de atributo derivado. Fica fora dos conjuntos de atributos iniciais. | Pode depender de normalização ou estatísticas de referência da origem. |
| `TLDLegitimateProb` | Contínua, real | Escore de legitimidade do TLD, segundo os metadados um atributo derivado. Denominador e janela de referência não confirmados. | `0.08` | Auditoria de possível proxy. Fica fora dos conjuntos de atributos iniciais. | Pode incorporar classes, dados futuros ou estatísticas do conjunto todo. |
| `URLCharProb` | Contínua, real | Escore derivado associado à probabilidade de caracteres na URL, inferido. Corpus e fórmula não confirmados. | `0.015` | Auditoria de possível proxy. Fica fora dos conjuntos de atributos iniciais. | Frequências estimadas com a base inteira podem contaminar o teste. |
| `TLDLength` | Discreta, inteiro | Comprimento do TLD, inferido. | `4` | Auditoria estrutural. O contrato supervisionado usa a categoria recalculada `url_tld`. | Pode refletir o mesmo sinal de `TLD`. |
| `NoOfSubDomain` | Discreta, inteiro | Contagem de subdomínios fornecida pela origem. A regra exata de separação de sufixos não está confirmada. | `2` | EDA de estrutura e auditoria. | Regra fixa por quantidade de pontos falha em sufixos compostos e serviços compartilhados. |
| `HasObfuscation` | Binária, inteiro | Indica ofuscação detectada pela origem. Critérios não confirmados. | `1` | Auditoria de sinais léxicos. | Percent-encoding legítimo pode ser confundido com ofuscação. |
| `NoOfObfuscatedChar` | Discreta, inteiro | Contagem de caracteres reconhecidos como ofuscados. Regra não confirmada. | `3` | Auditoria léxica. | A contagem depende da regra de reconhecimento e pode repetir outros sinais. |
| `ObfuscationRatio` | Contínua, real | Proporção de ofuscação com fórmula e denominador incertos. | `0.12` | Auditoria léxica. | Pode repetir a contagem e depender da normalização usada pela fonte. |
| `NoOfLettersInURL` | Discreta, inteiro | Contagem de letras na URL, inferida. | `21` | Auditoria. O contrato recalcula `url_letters`. | Conjunto de caracteres e representação Unicode podem alterar a contagem. |
| `LetterRatioInURL` | Contínua, real | Proporção de letras publicada pela fonte, com denominador exato incerto. | `0.72` | Auditoria e comparação de sinais correlacionados. | Colinearidade com a contagem de letras e o comprimento. |
| `NoOfDegitsInURL` | Discreta, inteiro | Contagem de dígitos na URL, inferida. | `3` | Auditoria. O contrato recalcula `url_digits`. | O tratamento de dígitos Unicode e de escapes pode variar. |
| `DegitRatioInURL` | Contínua, real | Proporção de dígitos publicada pela fonte, com denominador exato incerto. | `0.12` | Auditoria de redundância. | Relação com contagem de dígitos e comprimento. |
| `NoOfEqualsInURL` | Discreta, inteiro | Contagem de sinais `=`, inferida. | `2` | Auditoria. O contrato recalcula `url_equal_signs`. | Penalizar parâmetros de URL legítimos pode gerar falsos positivos. |
| `NoOfQMarkInURL` | Discreta, inteiro | Contagem de sinais `?`, inferida. | `1` | Auditoria da composição da URL. | O ponto de interrogação também pode aparecer como conteúdo de consulta. |
| `NoOfAmpersandInURL` | Discreta, inteiro | Contagem de sinais `&`, inferida. | `2` | Auditoria. O contrato recalcula `url_ampersands`. | Convenções de consulta e codificação alteram a frequência. |
| `NoOfOtherSpecialCharsInURL` | Discreta, inteiro | Contagem de outros caracteres especiais. Conjunto exato não confirmado. | `3` | Auditoria léxica. | Conjuntos de caracteres diferentes afetam a comparabilidade. |
| `SpacialCharRatioInURL` | Contínua, real | Proporção de caracteres especiais segundo a origem. Fórmula não confirmada. | `0.10` | Auditoria léxica. | Pode repetir atributos de contagem e comprimento. |
| `IsHTTPS` | Binária, inteiro | Indicador HTTPS fornecido pela origem. | `1` | EDA. O contrato supervisionado recalcula `url_scheme_is_https`. | HTTPS pode ocorrer em phishing. A proporção também reflete a seleção da base, e há divergência com o esquema da URL. |

### Conteúdo de página e rótulo

Os indicadores abaixo descrevem o conteúdo publicado no dataset ou a coleta da
página. A Parte 1 usa esses dados prontos para auditoria e EDA. Para reproduzir
em outro ambiente, atributos de página exigiriam acesso autorizado ao conteúdo
ou a uma telemetria já disponível no momento da previsão. Para vários sinais,
a regra descrita é inferida do nome e a extração exata permanece incerta.

| Campo | Tipo conceitual e físico | Definição e proveniência | Exemplo seguro | Relevância e transformação | Risco metodológico |
|---|---|---|---|---|---|
| `LineOfCode` | Discreta, inteiro | Número de linhas do código da página, inferido. | `180` | Auditoria do tamanho do conteúdo. | Minificação e diferenças de captura podem dominar o sinal. |
| `LargestLineLength` | Discreta, inteiro | Comprimento da maior linha do código, inferido. | `450` | EDA de dispersão e extremos. | Bundles ou HTML minificado geram caudas longas legítimas. |
| `HasTitle` | Binária, inteiro | Indica título reconhecido na página. | `1` | Auditoria de consistência com `Title`. | Falha de extração pode parecer ausência. |
| `Title` | Texto | Título coletado da página. | `Portal de exemplo` | Campo de auditoria. | Alta cardinalidade, dados sensíveis e conteúdo controlado pela página. |
| `DomainTitleMatchScore` | Contínua, real | Escore publicado de correspondência entre domínio e título, inferido. Fórmula não confirmada. | `65.0` | Auditoria de associação entre sinais. | Idioma, referência e normalização podem afetar a comparação. |
| `URLTitleMatchScore` | Contínua, real | Escore derivado de correspondência entre URL e título. Fórmula e referência não confirmadas. | `50.0` | Auditoria de associação entre sinais. | Usa conteúdo e pode depender de informação de referência de origem desconhecida. |
| `HasFavicon` | Binária, inteiro | Indica favicon reconhecido ou declarado, inferido. | `1` | Auditoria de elementos da página. | Presença e forma de declaração dependem do framework. |
| `Robots` | Binária, inteiro | Sinal sobre instruções a robôs. A fonte consultada deixa incerto se considera arquivo `robots.txt`, metadado HTML ou ambos. | `0` | Auditoria da descoberta/indexação. | Disponibilidade e regra de extração podem variar. |
| `IsResponsive` | Binária, inteiro | Indica página identificada como responsiva, inferido. | `1` | Auditoria de sinais de layout. | Método de aferição e momento da captura são incertos. |
| `NoOfURLRedirect` | Discreta, inteiro | Contagem associada a redirecionamentos da URL, inferida. A amostra contém 0 e 1. | `1` | Auditoria do comportamento observado na coleta. | Depende da sessão e pode estar indisponível na triagem inicial. |
| `NoOfSelfRedirect` | Discreta, inteiro | Contagem associada a redirecionamentos para o próprio site, inferida. A amostra contém 0 e 1. A definição de “próprio” é incerta. | `0` | Auditoria do comportamento observado na coleta. | A origem pode agrupar por host ou por domínio. O resultado depende da trajetória observada. |
| `HasDescription` | Binária, inteiro | Indica descrição detectada para a página, presumivelmente metadado. | `1` | Auditoria de estrutura HTML. | Presença depende da aplicação e da extração. |
| `NoOfPopup` | Discreta, inteiro | Contagem de pop-ups ou seus marcadores detectados. Regra exata não confirmada. | `1` | Auditoria de elementos interativos. | Detecção estática e execução seriam medidas distintas. |
| `NoOfiFrame` | Discreta, inteiro | Contagem de elementos `iframe`, inferida. | `2` | Auditoria de incorporação de páginas. | Iframes são comuns em integrações legítimas. |
| `HasExternalFormSubmit` | Binária, inteiro | Indica envio de formulário a destino externo, inferido. | `1` | Auditoria do destino aparente de formulários. | Pode sinalizar autenticação federada ou um processador contratado. |
| `HasSocialNet` | Binária, inteiro | Indica elemento, referência ou link associado a rede social. Regra incerta. | `1` | Auditoria de recursos de página. | A referência pode decorrer do template. |
| `HasSubmitButton` | Binária, inteiro | Indica botão de submissão identificado. | `1` | Auditoria de elementos de formulário. | Comportamento de botão pode aparecer apenas no DOM final. |
| `HasHiddenFields` | Binária, inteiro | Indica campo oculto identificado. | `0` | Auditoria de elementos de formulário. | Campos ocultos também carregam tokens e estado legítimos. |
| `HasPasswordField` | Binária, inteiro | Indica campo de senha identificado. | `1` | Auditoria de páginas que aparentam coletar credenciais. | Telas legítimas de login também contêm tal campo. |
| `Bank` | Binária, inteiro | Indicador associado a conteúdo bancário. Vocabulário e regra não confirmados. | `0` | Auditoria temática. | Pode refletir idioma e composição das fontes. |
| `Pay` | Binária, inteiro | Indicador associado a pagamento. Vocabulário e regra não confirmados. | `1` | Auditoria temática. | Associação a pagamento não confirma intenção. |
| `Crypto` | Binária, inteiro | Indicador associado a criptoativos. Vocabulário e regra não confirmados. | `0` | Auditoria temática. | Pode mudar conforme idioma, época e usos legítimos. |
| `HasCopyrightInfo` | Binária, inteiro | Indica marcador de direitos autorais identificado na página. | `1` | Auditoria temática. | Avisos são fáceis de copiar e a ausência admite várias causas. |
| `NoOfImage` | Discreta, inteiro | Contagem de imagens ou referências a imagens, inferida. | `8` | Auditoria de composição da página. | Recursos carregados dinamicamente podem escapar da contagem. |
| `NoOfCSS` | Discreta, inteiro | Contagem de recursos ou elementos CSS. A unidade exata não está confirmada. | `3` | Auditoria de composição da página. | Empacotamento e estilo inline alteram a contagem. |
| `NoOfJS` | Discreta, inteiro | Contagem de recursos ou elementos JavaScript. A unidade exata não está confirmada. | `4` | EDA e auditoria de composição da página. | Empacotamento e scripts inline alteram a contagem. |
| `NoOfSelfRef` | Discreta, inteiro | Contagem associada a referências ao próprio site, inferida. | `20` | Auditoria de navegação. | A definição de fronteira do site pode variar. |
| `NoOfEmptyRef` | Discreta, inteiro | Contagem associada a referências vazias, inferida. | `3` | Auditoria de navegação. | A inclusão de âncoras e marcadores depende da implementação. |
| `NoOfExternalRef` | Discreta, inteiro | Contagem associada a referências externas, inferida. | `7` | EDA e auditoria de navegação. | CDNs e serviços OAuth podem ser externos e legítimos. |
| `label` | Alvo binário, inteiro | `0` significa phishing, `1` legítimo, conforme a UCI. | `0` | Arquivo de rótulos alinhado por ID. Phishing é o evento positivo na avaliação. | Trocar o significado de 0 e 1 muda as métricas. Uso como atributo é vazamento direto. |

## Campos produzidos pela Parte 1

As fontes desses campos são as rotinas locais em
[`src/data/preparacao.py`](../src/data/preparacao.py) e
[`src/data/atributos.py`](../src/data/atributos.py). Os perfis
`sem_similaridade` e `com_similaridade` compartilham 12 atributos léxicos,
com o acréscimo de `URLSimilarityIndex` apenas no segundo. O pré-processador
supervisionado prepara imputação por mediana e escalonamento para números e
one-hot com categoria de ausente para `url_tld`. O ajuste é tarefa da parte
supervisionada no treino de cada dobra. A visão não supervisionada usa dez
sinais numéricos de estrutura e forma, ainda sujeitos ao viés de captura. Os
nomes dos arquivos e as instruções de acesso estão no
[contrato de dados](../docs/preparacao.md).

| Campo | Tipo e origem | Definição | Exemplo seguro | Relevância e transformação | Risco metodológico |
|---|---|---|---|---|---|
| `record_id` | Nominal, texto hexadecimal | SHA-256 da forma canônica da URL. | `a8b7…c901` | Chave de vínculo entre atributos, rótulos e metadados. | Hash sem segredo pode corresponder a entradas conhecidas. |
| `domain_group` | Nominal, texto hexadecimal | SHA-256 de uma chave derivada do domínio registrável, IP ou fallback descrito no contrato. | `a41c…34de` | Agrupamento de linhas relacionadas para a divisão e a validação cruzada. | Serviços compartilhados e fallbacks influenciam a cobertura. |
| `split` | Nominal, texto | Marcação da partição de domínio. | `train` | Seleção de `train` ou `test` pelo carregador. | Usar o teste para ajustar decisões invalida a avaliação reservada. |
| `group_method` | Nominal, texto interno | Método aplicado à chave de domínio, como entrada da PSL pública ou privada, IP ou fallback. | `psl_icann` | Contagem agregada de métodos em `qualidade.json`. | Fallback por rótulos do host aproxima o domínio registrável. |
| `parsed_host` | Nominal, texto interno | Host normalizado em ASCII e minúsculas para DNS, ou forma comprimida para IP. | `exemplo.test` | Auditoria de divergência com `Domain` e entrada para a chave de grupo. | Host original pode revelar entidade ou origem. |
| `url_chars` | Discreta, inteiro | Comprimento em caracteres do texto da URL após remover espaços nas extremidades. | `32` | Atributo numérico supervisionado e não supervisionado. | Comprimento reflete estilo e coleta, além da composição do endereço. |
| `url_host_chars` | Discreta, inteiro | Comprimento do host normalizado. | `12` | Atributo numérico supervisionado e não supervisionado. | Representação Unicode e normalização podem variar. |
| `url_path_chars` | Discreta, inteiro | Comprimento do caminho analisado da URL. | `6` | Atributo numérico supervisionado e não supervisionado. | Caminhos ausentes ou simplificados pela coleta podem separar coortes. |
| `url_query_chars` | Discreta, inteiro | Comprimento da consulta analisada da URL. | `8` | Atributo numérico supervisionado e não supervisionado. | A coleta pode remover consultas e alterar a distribuição do sinal. |
| `url_digits` | Discreta, inteiro | Contagem de caracteres classificados como dígitos por `str.isdigit()`. | `3` | Atributo numérico supervisionado e não supervisionado. | Tem relação com o comprimento e com a codificação usada na amostra. |
| `url_letters` | Discreta, inteiro | Contagem de caracteres classificados como letras por `str.isalpha()`. | `22` | Atributo numérico supervisionado e não supervisionado. | Tem relação com o comprimento e com a língua/codificação. |
| `url_percent_signs` | Discreta, inteiro | Contagem de caracteres `%` no texto da URL. | `2` | Atributo numérico supervisionado e não supervisionado. | Escape percentual é comum em URLs legítimas. |
| `url_equal_signs` | Discreta, inteiro | Contagem de caracteres `=` no texto da URL. | `1` | Atributo numérico supervisionado e não supervisionado. | Também mede padrões de parâmetros legítimos. |
| `url_ampersands` | Discreta, inteiro | Contagem de caracteres `&` no texto da URL. | `1` | Atributo numérico supervisionado e não supervisionado. | Também mede padrões de parâmetros legítimos. |
| `url_host_is_ip` | Binária, inteiro | Indica que o host analisado é um IP reconhecido. | `0` | Atributo numérico supervisionado e não supervisionado. | Tem utilidade limitada para endereços em formatos alternativos. |
| `url_scheme_is_https` | Binária, inteiro | Indica esquema `https` na própria string. | `1` | Atributo numérico nas duas configurações supervisionadas. | O esquema não mede validade de certificado e é sensível à composição das coortes. |
| `url_tld` | Nominal, texto | Último rótulo do host ASCII analisado. Ausente para IP e host sem múltiplos rótulos. | `test` | Categoria nas duas configurações supervisionadas. | É distinto do domínio registrável e pode memorizar frequência da amostra. |

## Phishing Websites, UCI 327

As colunas e os níveis abaixo foram conferidos no `Training Dataset.arff` e
as definições no `Phishing Websites Features.docx`, do mesmo ZIP. O ARFF tem
11.055 linhas, 30 atributos e `Result`. Como o DOCX apresenta regras conceituais,
quando os níveis da regra diferem dos valores gravados, o contrato deve seguir
o ARFF e registrar a incerteza. O ZIP inclui também `.old.arff`, com
esquema diferente, por isso toda a tabela usa o arquivo principal. A base se
destina a estudo complementar e fica fora do fluxo PhiUSIIL. [UCI 327](https://archive.ics.uci.edu/dataset/327/phishing+websites)

### Ordinais observadas

Nas oito colunas abaixo, o ARFF usa `-1` (sinal de phishing), `0` (sinal
suspeito) e `1` (sinal de legitimidade), conforme as regras correspondentes
do DOCX. O risco ordinal cresce de `1` para `0` e `-1`. Os exemplos são
códigos do atributo, independentes do rótulo final. Em eventual modelagem
complementar, a ordenação pode ser preservada, registrando sua semântica e
a hipótese de espaçamento entre níveis adotada pelo método.

| Campo | Tipo e origem | Definição conforme o DOCX | Exemplo seguro | Relevância e transformação | Risco metodológico |
|---|---|---|---|---|---|
| `URL_Length` | Ordinal, categoria ARFF codificada | Faixas de comprimento da URL. A regra do DOCX cita abaixo de 54, 54–75 e acima de 75 caracteres. | `0` | Sinal de extensão para comparar com as medidas da URL do projeto. Manter o nível ordinal. | Limiares foram derivados de uma população de estudo e perdem nuances. |
| `having_Sub_Domain` | Ordinal, categoria ARFF codificada | Faixas pelo número de pontos depois de aplicar a heurística de domínio descrita pelos autores. | `0` | Sinal de profundidade. Manter o nível ordinal. | A heurística pode divergir da Public Suffix List usada pelo projeto. |
| `SSLfinal_State` | Ordinal, categoria ARFF codificada | Combina HTTPS, confiança no emissor e idade do certificado na heurística do DOCX. | `0` | Sinal de protocolo e certificado. Manter o nível ARFF. | O texto de discussão e a regra citam idades distintas. O certificado observado depende da época e do ambiente. |
| `URL_of_Anchor` | Ordinal, categoria ARFF codificada | Faixas de proporção de âncoras externas ou sem destino efetivo. | `0` | Sinal de coerência de links. Manter o nível ordinal. | Depende do HTML e da regra de referência externa. |
| `Links_in_tags` | Ordinal, categoria ARFF codificada | Faixas de proporção de links extraídos de elementos de metadados, scripts e recursos CSS/HTML. | `0` | Sinal de dependência de outros domínios. Manter o nível ordinal. | Bibliotecas externas e CDNs são comuns em páginas legítimas. |
| `SFH` | Ordinal, categoria ARFF codificada | Agrupa destinos de formulário em vazios, externos ou compatíveis com o site. | `0` | Sinal de destino de submissão. Manter o nível ordinal. | Disponibilidade exige inspeção de página ou telemetria. Integrações legítimas podem ser externas. |
| `web_traffic` | Ordinal, categoria ARFF codificada | Heurística de popularidade segundo classificação histórica de tráfego, incluindo ausência de referência. | `-1` | Sinal de cobertura/popularidade. Manter o nível ordinal em comparações históricas. | Popularidade depende da época e da fonte. Ausência não distingue site novo de phishing. |
| `Links_pointing_to_page` | Ordinal, categoria ARFF codificada | Faixas de contagem de links que apontam à página. | `0` | Sinal de referências recebidas. Manter o nível de contagem agrupada. | Indexação e janela de coleta influenciam o valor. |

### Binárias observadas e alvo

O tipo físico abaixo é categoria ARFF gravada com valores numéricos discretos.
O domínio `{-1, 1}` descreve os dois códigos observados nos campos
binários, com exceção de `Redirect`. O estudo complementar deve preservar a
proveniência por campo e controlar a janela de referência de dados externos.

| Campo | Tipo e origem | Definição conforme o DOCX | Exemplo seguro | Relevância e transformação | Risco metodológico |
|---|---|---|---|---|---|
| `having_IP_Address` | Binária, ARFF ±1 | Indica IP no campo de domínio. | `-1` | Comparação de estrutura. Preservar os dois códigos da fonte. | IP aparece legitimamente em alguns ambientes. |
| `Shortining_Service` | Binária, ARFF ±1 | Detecta serviço de encurtamento de URL. | `-1` | Estudos de encurtamento. Preservar os dois códigos. | Cobertura da lista varia no tempo. |
| `having_At_Symbol` | Binária, ARFF ±1 | Identifica o símbolo `@` na URL. | `-1` | Comparação léxica. Preservar os dois códigos. | O significado varia conforme a posição no texto. |
| `double_slash_redirecting` | Binária, ARFF ±1 | Heurística pela posição da última barra dupla na URL. | `-1` | Comparação de estrutura. Preservar os dois códigos. | A posição da barra dupla é uma heurística da fonte. |
| `Prefix_Suffix` | Binária, ARFF ±1 | Indica hífen no domínio. | `-1` | Comparação de composição do host. Preservar os dois códigos. | Hífens são válidos em domínios legítimos. |
| `Domain_registeration_length` | Binária, ARFF ±1 | Faixa do período de registro, segundo heurística de vencimento do DOCX. | `-1` | Estudo de sinais de registro. Preservar os dois códigos. | Prazo depende da data de consulta e pode desaparecer de fontes públicas. |
| `Favicon` | Binária, ARFF ±1 | Heurística para favicon hospedado fora do domínio da página. | `-1` | Estudo de referências externas. Preservar os dois códigos. | CDN legítima pode acionar o sinal. |
| `port` | Binária, ARFF ±1 | Heurística de estado esperado de portas no DOCX. | `1` | Metadado histórico de serviço. Preservar os dois códigos. | Depende da rede, política de acesso e momento da observação. |
| `HTTPS_token` | Binária, ARFF ±1 | Procura token relacionado a HTTPS no domínio. | `-1` | Sinal léxico de host. Preservar os dois códigos. | É distinto do esquema HTTPS e da validade do certificado. |
| `Request_URL` | Binária, ARFF ±1 | Sinal ligado à proporção dos recursos da página hospedados externamente. | `1` | Usar domínio binário observado. O DOCX descreve três níveis e o mapeamento da faixa suspeita para o ARFF é incerto. | Mapeamento não documentado e dependência de captura de página. |
| `Submitting_to_email` | Binária, ARFF ±1 | Indica que a submissão de dados é associada a envio de e-mail. | `-1` | Estudo de formulários. Preservar os dois códigos. | A análise pode precisar de conteúdo além da URL. |
| `Abnormal_URL` | Binária, ARFF ±1 | Heurística de correspondência de identidade de host/URL com dados de registro. | `1` | Estudo de identidade de domínio. Preservar os dois códigos. | Disponibilidade e qualidade dos dados de registro variam. |
| `Redirect` | Binária, ARFF 0/1 | Sinal relacionado à quantidade de redirecionamentos. | `0` | Preservar 0/1 e registrar a ambiguidade entre os dois códigos gravados e as três categorias descritas no DOCX. | A equivalência semântica com sinais ordinais da fonte é incerta. |
| `on_mouseover` | Binária, ARFF ±1 | Sinal de alteração da apresentação da barra de status em evento de mouse. | `-1` | Estudo histórico de interface. Preservar os dois códigos. | O comportamento depende do navegador e do conteúdo. |
| `RightClick` | Binária, ARFF ±1 | Sinal de tentativa de desabilitar clique direito. | `-1` | Estudo histórico de interface. Preservar os dois códigos. | Reação do navegador e usos legítimos variam. |
| `popUpWidnow` | Binária, ARFF ±1 | Sinal de janela pop-up que contém campos de texto. | `-1` | Estudo de interação. Preservar os dois códigos e a grafia original. | A obtenção pode depender do estado de execução da página. |
| `Iframe` | Binária, ARFF ±1 | Heurística de uso de `iframe` na página. | `-1` | Estudo de incorporação de conteúdo. Preservar os dois códigos. | Incorporação é amplamente usada também em páginas legítimas. |
| `age_of_domain` | Binária, ARFF ±1 | Faixa de idade do domínio com base na data de registro observada. | `1` | Estudo de maturidade de domínio. Preservar os dois códigos. | A idade precisa representar o instante da observação. |
| `DNSRecord` | Binária, ARFF ±1 | Heurística sobre existência de registro DNS. | `1` | Metadado histórico de resolução. Preservar os dois códigos. | Resolução pode variar conforme o horário, ambiente e disponibilidade. |
| `Page_Rank` | Binária, ARFF ±1 | Faixa de valor de PageRank segundo o limiar do DOCX. | `1` | Estudo de popularidade histórica. Preservar os dois códigos. | Cobertura e idade da referência podem dominar a associação. |
| `Google_Index` | Binária, ARFF ±1 | Indica presença em índice de busca da época. | `1` | Estudo de visibilidade. Preservar os dois códigos. | O índice muda com o tempo e pode incorporar informação futura. |
| `Statistical_report` | Binária, ARFF ±1 | Sinal de associação com listas históricas de IPs ou domínios de phishing. | `-1` | Auditoria da proveniência antes de qualquer uso em modelos. | Pode ser proxy direto do alvo ou compartilhar origem com os rótulos. |
| `Result` | Alvo binário, ARFF ±1 | Classe do site na UCI 327. `-1` significa phishing e `1` legítimo. | `-1` | Manter como rótulo separado. A base atual UCI 967 usa outro código para phishing. | Misturar as bases por valor numérico gera inconsistência semântica. |

## PhishTank `online-valid`

O feed complementar do Cisco Talos reúne casos de phishing verificados e online
no instante do snapshot. A documentação pública define as colunas CSV abaixo.
Os tipos físicos descrevem sua representação textual no CSV. As transformações
são propostas para a Parte 4. [Documentação do desenvolvedor](https://phishtank.org/developer_info.php)

| Campo | Tipo e origem | Definição | Exemplo seguro | Relevância e transformação | Risco metodológico |
|---|---|---|---|---|---|
| `phish_id` | Identificador nominal, inteiro positivo no CSV | ID da denúncia no PhishTank. | `12345` | Deduplicar registros repetidos em snapshots preservando a proveniência. | O ID liga uma denúncia, e campanhas podem ter muitos IDs. |
| `url` | Texto | URL denunciada. | `hxxps[://]exemplo[.]test` | Auditoria local como texto. | Endereço potencialmente perigoso e de alta cardinalidade. |
| `phish_detail_url` | Texto | Endereço da página da denúncia no serviço. | `hxxps[://]portal[.]test/caso/12345` | Referência de origem a preservar em dados locais. | Página pode expor evidências e endereços. |
| `submission_time` | Temporal, texto ISO 8601 | Data e hora da denúncia no PhishTank. | `2025-02-04T14:00:00+00:00` | Interpretar fuso e agregar denúncias por janela temporal. | Registra a denúncia, que pode ocorrer depois do início da campanha. |
| `verified` | Binária em conceito, texto | Indicador de verificação comunitária. O recorte documentado contém `yes`. | `yes` | Verificação de cobertura do snapshot. | Campo constante no recorte e ligado ao próprio critério de inclusão. |
| `verification_time` | Temporal, texto ISO 8601 | Data e hora da confirmação do caso pela comunidade. | `2025-02-04T15:05:00+00:00` | Validar os fusos e medir tempo entre denúncia e verificação. | Informação futura para previsão anterior à verificação. |
| `online` | Binária em conceito, texto | Sinal de que o caso está online. O recorte documentado contém `yes`. | `yes` | Examinar a composição e cobertura do snapshot. | Exclui casos indisponíveis na coleta, gerando viés de sobrevivência. |
| `target` | Nominal, texto | Empresa ou marca imitada quando identificada. | `Banco Exemplo` | Normalizar nomes com regra transparente e contar ausentes antes do ranking. | Cobertura incompleta e variantes de nomes podem mudar posições no ranking. |

No snapshot de 19/12/2026 (41.567 linhas), `verified` e `online` valem `yes` em todas as
linhas, nenhum campo está vazio e `target` vale `Other` em 37.786 linhas (90,9%). Alguns
nomes de `target` vêm com entidades HTML (`AT&amp;T`) e com UTF-8 codificado duas vezes
(`SociÃ©tÃ©`); a regra de normalização da Parte 4 conserta os dois casos
(`src/model/temporal.py`).
