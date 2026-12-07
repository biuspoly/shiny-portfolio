"""Contornos para o Python do navegador (Shinylive: Pyodide, 32 bits).

O polars empacotado ali quebra no pl.read_parquet, no write_parquet e no to_pandas() com texto. As
funções abaixo fazem o mesmo trabalho pelo pyarrow, com o mesmo resultado nos dois ambientes.

pandas e pyarrow entram só quando usados: importá-los na abertura somava um terço do tempo para o
app subir, e a primeira tela (Visão Geral) não precisa de nenhum dos dois.
"""

import sys

import polars as pl

NO_NAVEGADOR = sys.platform == "emscripten"


def para_pandas(tabela: pl.DataFrame):
    import pandas as pd

    return pd.DataFrame({coluna: tabela[coluna].to_list() for coluna in tabela.columns})


def ler_parquet(caminho, columns: list[str] | None = None) -> pl.DataFrame:
    """No servidor o polars lê direto; no navegador o pl.read_parquet quebra, e o pyarrow lê."""
    if not NO_NAVEGADOR:
        return pl.read_parquet(caminho, columns=columns)
    import pyarrow.parquet as pq

    return pl.from_arrow(pq.read_table(caminho, columns=columns))


def gravar_parquet(tabela: pl.DataFrame, caminho, esquema) -> None:
    """Grava com o esquema do coletor (o app em R lê os mesmos arquivos e espera os mesmos tipos)."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    colunas = {campo.name: tabela[campo.name].to_list() for campo in esquema}
    pq.write_table(pa.table(colunas, schema=esquema), caminho)
