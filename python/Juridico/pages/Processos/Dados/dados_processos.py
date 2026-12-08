from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
from shiny import ui

from core import dados
from core.compat import para_pandas
from core.largura_tabela import ColunaLargura
from core.selo_banco import selo_banco_html

if TYPE_CHECKING:  # o pandas só entra quando a tabela é montada (pesa na abertura do app)
    import pandas as pd

# Colunas da tela (a ficha ao lado mostra o resto); o Excel leva todas. Somam ~560px, a largura da
# tabela numa tela de 1366px (com 685px, "Últ. movimento" e "Dias parado" ficavam fora do card).
COLUNAS = [
    ColunaLargura("Banco", 52),
    ColunaLargura("Número", 170),
    ColunaLargura("TJ", 46),
    ColunaLargura("Classe", 132),
    ColunaLargura("Últ. movimento", 88),
    ColunaLargura("Dias parado", 70),
]


def recortar(base: dados.Base, bancos: list[str], tribunais: list[str], termo: str, so_parados: bool) -> pl.DataFrame:
    tabela = dados.filtrar_processos(base, bancos, tribunais)
    if so_parados:
        tabela = tabela.filter(pl.col("dias_sem_movimento") >= dados.DIAS_PARADO)
    termo = (termo or "").strip().lower()
    if termo:
        filtro = pl.col("classe").str.to_lowercase().str.contains(termo, literal=True) | pl.col(
            "orgao"
        ).str.to_lowercase().str.contains(termo, literal=True)
        digitos = dados.so_digitos(termo)
        if digitos:
            filtro = filtro | pl.col("numero").str.replace_all(r"\D", "").str.contains(digitos, literal=True)
        tabela = tabela.filter(filtro)
    return tabela.sort("ultima_comunicacao", "numero", descending=[True, False])


def _colunas_texto(lista: pl.DataFrame) -> dict:
    return {
        "Número": lista["numero"].to_list(),
        "TJ": lista["tribunal"].to_list(),
        "Classe": lista["classe"].to_list(),
        "Órgão": lista["orgao"].to_list(),
        "Últ. comunicação": [dados.data_br(d) for d in lista["ultima_comunicacao"].to_list()],
        "Últ. movimento": [dados.data_br(d) for d in lista["ultimo_movimento_dia"].to_list()],
        "Dias parado": lista["dias_sem_movimento"].to_list(),
        "Movimentos": lista["movimentos"].to_list(),
    }


def tabela_exibicao(lista: pl.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """A tabela da tela: o banco com o selo (HTML) e as linhas paradas em destaque."""
    import pandas as pd

    texto = _colunas_texto(lista)
    tabela = pd.DataFrame(
        {
            "Banco": [ui.HTML(selo_banco_html(b, com_nome=False)) for b in lista["banco"].to_list()],
            **{c.coluna: texto[c.coluna] for c in COLUNAS[1:]},
        }
    )
    estilos = [{"cols": ["Classe"], "class": "texto-esq"}]
    paradas = [
        i for i, d in enumerate(lista["dias_sem_movimento"].to_list()) if d is not None and d >= dados.DIAS_PARADO
    ]
    if paradas:
        estilos.append({"rows": paradas, "class": "linha-parada"})
    return tabela, estilos


def tabela_exportar(lista: pl.DataFrame) -> pd.DataFrame:
    return para_pandas(pl.DataFrame({"Banco": lista["banco"], **_colunas_texto(lista)}, strict=False))


def processo(base: dados.Base, numero: str | None) -> dict | None:
    if not numero:
        return None
    linha = base.processos.filter(pl.col("numero") == numero)
    return linha.row(0, named=True) if linha.height else None


def movimentos_por_mes(base: dados.Base, numero: str) -> tuple[list[str], list[int]]:
    movs = base.movimentos.filter(pl.col("numero") == numero)
    if not movs.height:
        return [], []
    por_mes = (
        movs.with_columns(pl.col("data_hora").dt.strftime("%Y-%m").alias("mes"))
        .group_by("mes")
        .len()
        .sort("mes")
        .tail(24)
    )
    return [f"{m[5:]}/{m[2:4]}" for m in por_mes["mes"].to_list()], por_mes["len"].to_list()
