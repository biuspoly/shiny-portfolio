from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl
from shiny import ui

from core import dados
from core.largura_tabela import ColunaLargura
from core.selo_banco import selo_banco_html

if TYPE_CHECKING:  # o pandas só entra quando a tabela é montada (pesa na abertura do app)
    import pandas as pd

TETO_DJEN = 200  # o DJEN devolve no máximo isto por consulta

COLUNAS = [
    ColunaLargura("Banco", 150),
    ColunaLargura("Coletado em", 125),
    ColunaLargura("Fonte", 60),
    ColunaLargura("TJ", 55),
    ColunaLargura("Janela", 165),
    ColunaLargura("Registros", 80),
    ColunaLargura("Processos", 80),
    ColunaLargura("Segundos", 75),
    ColunaLargura("Erro", 120),
]

COMO_ATUALIZA = (
    "O coletor em R usa a biblioteca **RJud** e roda da raiz do repositório:\n\n"
    "```\nRscript coleta/juridico/coletar_juridico.R 30 40\n```\n\n"
    "1. **DJEN**: busca as comunicações de cada banco (pela razão social) em cada TJ, nos últimos 30 dias.\n"
    "2. **Carteira**: mantém os processos de antes e completa com os mais recentes, até 40 por banco.\n"
    "3. **DataJud**: consulta cadastro e movimentos só do processo novo ou que teve comunicação depois da "
    "última consulta; o que deu erro (o 429 da API) fica para a próxima.\n\n"
    "Grava `processos`, `comunicacoes`, `movimentos` e `coletas` em parquet; o app em R lê os mesmos arquivos.\n\n"
    "Dados **reais e públicos**, só metadados processuais: nada de texto de decisão, advogado ou link. Os "
    "bancos aparecem como exemplo de carteira; a Fictícia Distribuidora é uma marca de demonstração."
)


def recortar(base: dados.Base, bancos: list[str], tribunais: list[str]) -> pl.DataFrame:
    tabela = base.coletas
    if not tabela.height:
        return tabela
    if bancos:
        tabela = tabela.filter(pl.col("banco").is_in(bancos))
    if tribunais:
        tabela = tabela.filter(pl.col("tribunal").is_in(tribunais))
    return tabela.sort("coletado_em", descending=True)


def ultima(coletas: pl.DataFrame) -> pl.DataFrame:
    """As consultas do dia da coleta mais recente."""
    if not coletas.height:
        return coletas
    return coletas.filter(pl.col("coletado_em").str.slice(0, 10) == coletas["coletado_em"][0][:10])


def resumo(ultimas: pl.DataFrame, base: dados.Base) -> dict:
    if not ultimas.height:
        return {"quando": "-", "janela": "nenhuma coleta gravada", "registros": 0, "processos": 0, "no_teto": 0,
                "consultas": 0, "minutos": "-", "media": 0, "erros": 0,
                "esperando": 0}  # fmt: skip
    return {
        "quando": dados.data_hora_br(ultimas["coletado_em"][0]),
        "janela": f"janela {dados.data_br(ultimas['janela_inicio'][0])} a {dados.data_br(ultimas['janela_fim'][0])}",
        "registros": ultimas["registros"].sum(),
        "processos": ultimas["processos"].sum(),
        "no_teto": ultimas.filter(pl.col("registros") >= TETO_DJEN).height,
        "consultas": ultimas.height,
        "minutos": f"{ultimas['segundos'].sum() / 60:.1f} min".replace(".", ","),
        "media": ultimas["segundos"].mean(),
        "erros": ultimas.filter(pl.col("erro").is_not_null()).height,
        "esperando": base.processos.filter(pl.col("situacao_datajud") == "erro").height,
    }


def tabela_exibicao(coletas: pl.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    import pandas as pd

    tabela = pd.DataFrame(
        {
            "Banco": [ui.HTML(selo_banco_html(b)) for b in coletas["banco"].to_list()],
            "Coletado em": [dados.data_hora_br(t) for t in coletas["coletado_em"].to_list()],
            "Fonte": coletas["fonte"].to_list(),
            "TJ": coletas["tribunal"].to_list(),
            "Janela": [
                f"{dados.data_br(a)} a {dados.data_br(b)}"
                for a, b in zip(coletas["janela_inicio"].to_list(), coletas["janela_fim"].to_list(), strict=True)
            ],
            "Registros": coletas["registros"].to_list(),
            "Processos": coletas["processos"].to_list(),
            "Segundos": coletas["segundos"].to_list(),
            "Erro": coletas["erro"].fill_null("").to_list(),
        }
    )
    no_teto = [i for i, r in enumerate(coletas["registros"].to_list()) if r is not None and r >= TETO_DJEN]
    com_erro = [i for i, e in enumerate(coletas["erro"].to_list()) if e]
    estilos = []
    if no_teto:
        estilos.append({"rows": no_teto, "cols": ["Registros"], "style": {"color": "#8a6424", "font-weight": "bold"}})
    if com_erro:
        estilos.append({"rows": com_erro, "class": "linha-parada"})
    return tabela, estilos
