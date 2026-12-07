from dataclasses import dataclass
from datetime import date, timedelta

import polars as pl

from core import dados


@dataclass
class Recorte:
    processos: pl.DataFrame
    comunicacoes: pl.DataFrame


def recortar(base: dados.Base, bancos: list[str], tribunais: list[str], inicio: date, fim: date) -> Recorte:
    processos = dados.filtrar_processos(base, bancos, tribunais)
    comunicacoes = dados.filtrar_comunicacoes(base, bancos, tribunais, inicio, fim).filter(
        pl.col("numero").is_in(processos["numero"].to_list())
    )
    return Recorte(processos, comunicacoes)


def parados(processos: pl.DataFrame) -> pl.DataFrame:
    return processos.filter(pl.col("dias_sem_movimento") >= dados.DIAS_PARADO)


def resumo_por_banco(recorte: Recorte) -> list[dict]:
    """Processos, comunicações e parados de cada banco (o processo com dois bancos conta nos dois)."""
    saida = []
    for banco in dados.BANCOS:
        do_banco = recorte.processos.filter(pl.col("bancos").str.contains(banco, literal=True))
        saida.append(
            {
                "banco": banco,
                "processos": do_banco.height,
                "comunicacoes": recorte.comunicacoes.filter(pl.col("banco") == banco).height,
                "parados": parados(do_banco).height,
            }
        )
    return saida


def series_por_dia(comunicacoes: pl.DataFrame, inicio: date, fim: date) -> tuple[list[str], dict[str, list[int]]]:
    dias = [inicio + timedelta(days=i) for i in range((fim - inicio).days + 1)]
    contagem = {
        (linha["banco"], linha["data"]): linha["len"]
        for linha in comunicacoes.group_by("banco", "data").len().iter_rows(named=True)
    }
    presentes = set(comunicacoes["banco"].to_list())
    series = {b: [contagem.get((b, d), 0) for d in dias] for b in dados.BANCOS if b in presentes}
    return [d.strftime("%d/%m") for d in dias], series


def valores_mapa(processos: pl.DataFrame) -> dict[tuple[str, str], int]:
    return {
        (r["banco"], r["tribunal"]): r["len"]
        for r in processos.group_by("banco", "tribunal").len().iter_rows(named=True)
    }
