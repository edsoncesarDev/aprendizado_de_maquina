"""Verifica o recorte de treino usado pela análise exploratória."""

import pandas as pd

from src.data.eda import load_training_data


def test_eda_loads_only_training_ids_with_labels_aligned(tmp_path):
    pd.DataFrame({"record_id": ["a", "b", "c"], "split": ["train", "test", "train"]}).to_parquet(
        tmp_path / "particoes.parquet", index=False
    )
    pd.DataFrame({"record_id": ["b", "a", "c"], "URLLength": [999, 12, 45]}).to_parquet(
        tmp_path / "atributos.parquet", index=False
    )
    pd.DataFrame({"record_id": ["c", "b", "a"], "label": [0, 1, 1]}).to_parquet(
        tmp_path / "rotulos.parquet", index=False
    )

    result = load_training_data(tmp_path)

    assert list(result.index) == ["a", "c"]
    assert result["URLLength"].tolist() == [12, 45]
    assert result["label"].tolist() == [1, 0]
