# Status do projeto

## Parte 1 · Dados e preparação

| Entrega | Evidência observada |
|---|---|
| Entendimento de negócio e critérios | Três objetivos sobre phishing e URLs maliciosas, Canvas e metas de avaliação em [negócio](entendimento-negocio.md) e [critérios de sucesso](criterios-sucesso.md) |
| Origem e dicionário | UCI 967 conferida por hashes. UCI 327 e DOCX verificados. Campos e cobertura do PhishTank documentados. |
| Qualidade e preparação | 235.795 linhas na origem e 234.894 no supervisionado. A base não supervisionada tem 234.895 registros, com um rótulo de avaliação ausente por conflito. |
| Separação por domínio | 189.866 registros de treino e 45.028 de teste. Sobreposição de grupos, IDs e URLs igual a zero. |
| Reprodutibilidade | Uma geração independente reproduziu os seis Parquets e os dois JSONs tratados byte a byte. |
| Perfis de atributos | Perfis com e sem índice verificados no treino. O perfil não supervisionado tem seleção fixa de atributos e rótulos em uma relação separada. |
| EDA do objetivo 1 | Notebook executado no treino com cinco figuras e nove tabelas de apoio. Os resultados estão na [análise exploratória](analise-exploratoria.md). |
| Validações locais | Ruff, Pytest, pre-commit nos arquivos da entrega e build estrito do MkDocs passaram. |

O diagnóstico e o contrato estão em [entendimento dos dados](entendimento-dados.md)
e [preparação dos dados](preparacao.md).

## Continuidade da equipe

| Etapa | Situação e próximo passo |
|---|---|
| Parte 2 · Aprendizado supervisionado | Pendente. Usar os dados preparados por `record_id`, manter `domain_group` nas dobras do treino e comparar os perfis `sem_similaridade` e `com_similaridade`. Phishing é a classe positiva de código `0`. |
| Parte 3 · Aprendizado não supervisionado | Concluída. K-Means, Hierárquica, DBSCAN (atributos e n-gramas) e PCA, com comparação posterior com os rótulos. Resultados em [modelagem não supervisionada](modelagem-nao-supervisionada.md). |
| Parte 4 · Tempo, integração e finalização | Pendente. Verificar os termos e a cobertura do PhishTank antes da coleta para análise temporal e de marcas. |

A PhiUSIIL carece de datas confiáveis por linha, portanto a generalização
temporal permanece sem avaliação. Os nomes dos responsáveis pelas Partes 2
a 4 aguardam confirmação.
