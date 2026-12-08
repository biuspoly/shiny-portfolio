from dataclasses import dataclass
from datetime import date, timedelta

import polars as pl
from shiny import ui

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


def bancos_do_recorte(processos: pl.DataFrame) -> list[str]:
    """Os bancos da coleta e os outros que o recorte tem (salvos pela Consulta ao Vivo)."""
    presentes = {b for lista in processos["bancos"].drop_nulls().to_list() for b in lista.split(", ") if b}
    return dados.BANCOS + sorted(presentes - set(dados.BANCOS), key=str.casefold)


def resumo_por_banco(recorte: Recorte) -> list[dict]:
    """Processos, comunicações e parados de cada banco (o processo com dois bancos conta nos dois)."""
    saida = []
    for banco in bancos_do_recorte(recorte.processos):
        do_banco = recorte.processos.filter(pl.col("bancos").str.split(", ").list.contains(banco))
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
    ordem = dados.BANCOS + sorted(presentes - set(dados.BANCOS), key=str.casefold)
    series = {b: [contagem.get((b, d), 0) for d in dias] for b in ordem if b in presentes}
    return [d.strftime("%d/%m") for d in dias], series


def valores_mapa(processos: pl.DataFrame) -> dict[tuple[str, str], int]:
    return {
        (r["banco"], r["tribunal"]): r["len"]
        for r in processos.group_by("banco", "tribunal").len().iter_rows(named=True)
    }


def mais_parados(processos: pl.DataFrame, quantos: int) -> list[dict]:
    return (
        processos.filter(pl.col("dias_sem_movimento").is_not_null())
        .sort("dias_sem_movimento", descending=True)
        .head(quantos)
        .select("numero", "banco", "tribunal", "classe", "dias_sem_movimento")
        .to_dicts()
    )


def tabela_bancos(recorte: Recorte):
    """Por banco, para o render.data_frame: o selo do banco e os três números."""
    import pandas as pd

    from core.selo_banco import selo_banco_html

    linhas = [linha for linha in resumo_por_banco(recorte) if linha["processos"]]
    return pd.DataFrame(
        {
            "Banco": [ui.HTML(selo_banco_html(linha["banco"])) for linha in linhas],
            "Processos": [linha["processos"] for linha in linhas],
            "Comunicações": [linha["comunicacoes"] for linha in linhas],
            "Parados": [linha["parados"] for linha in linhas],
        }
    )


def tabela_parados(lista: list[dict]):
    import pandas as pd

    from core.selo_banco import selo_banco_html

    return pd.DataFrame(
        {
            "Banco": [ui.HTML(selo_banco_html(p["banco"], com_nome=False)) for p in lista],
            "Número": [p["numero"] for p in lista],
            "TJ": [p["tribunal"] for p in lista],
            "Classe": [p["classe"] for p in lista],
            "Dias": [p["dias_sem_movimento"] for p in lista],
        }
    )
