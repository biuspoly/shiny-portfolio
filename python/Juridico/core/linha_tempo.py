"""Linha do tempo do processo numa tabela do Shiny: movimentos do DataJud e comunicações do DJEN."""

from shiny import render

from core import dados
from core.cores import DESTAQUE, DOURADO
from core.largura_tabela import ColunaLargura, gerar_css_larguras

LIMITE_EVENTOS = 80
LARGURAS = [
    ColunaLargura("Data", 118),
    ColunaLargura("Fonte", 72),
    ColunaLargura("Evento", 230),
    ColunaLargura("Detalhe", 320),
]


def tabela_eventos(eventos: list[dict], altura: str = "380px", com_detalhe: bool = True) -> render.DataTable:
    import pandas as pd  # só aqui: o pandas pesa na abertura do app

    eventos = eventos[:LIMITE_EVENTOS]
    colunas = {
        "Data": [dados.data_br(e["quando"]) for e in eventos],
        "Fonte": [e["fonte"] for e in eventos],
        "Evento": [e["titulo"] or "" for e in eventos],
    }
    if com_detalhe:
        colunas["Detalhe"] = [e["detalhe"] or "" for e in eventos]
    do_djen = [i for i, e in enumerate(eventos) if e["fonte"] == "DJEN"]
    estilos = [
        {"cols": ["Fonte"], "style": {"color": DESTAQUE, "font-weight": "bold"}},
        {"cols": [c for c in ("Evento", "Detalhe") if c in colunas], "class": "texto-esq"},
    ]
    if do_djen:
        estilos.append({"rows": do_djen, "cols": ["Fonte"], "style": {"color": DOURADO}})
    return render.DataTable(
        pd.DataFrame(colunas), styles=estilos, height=altura, width="100%", summary=False, selection_mode="none"
    )


def css_larguras(seletor: str, com_detalhe: bool = True) -> str:
    # Sem o detalhe, o evento fica com a sobra da largura (sem largura fixa).
    larguras = LARGURAS if com_detalhe else LARGURAS[:2]
    return gerar_css_larguras(seletor, larguras)
