# Implementação e Inferência do Classificador

## 1. Reprodução do Pipeline de Treinamento
O módulo `src/model/treinamento.py` automatiza o carregamento dos dados particionados, a inversão do rótulo alvo, a criação da variável ordinal, o treinamento comparativo nos Cenários A e B, a geração dos gráficos de importância e a exportação do modelo vencedor.

Para executar o pipeline completo a partir da raiz do projeto:

```bash
uv run python -m src.data.ingestao
uv run python -m src.data.preparacao
uv run python -m src.model.treinamento