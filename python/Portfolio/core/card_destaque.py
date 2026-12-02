# Card compacto de projeto em destaque, da Visão Geral (versão Python do core/card_destaque.R).
# Recebe a lista de dicionários da página e o id do projeto; lê o dicionário daquele projeto.
#
# Chaves esperadas em cada dicionário:
#   id, titulo, descricao, print, link
#   selos -> um ou dois textos curtos (ex.: ["Shiny Python", "Polars"])
#   modo  -> "app" (abre no modal), "pdf" (o PDF sozinho no modal), "repo" (GitHub em nova aba) ou
#            "externo" (site em nova aba)

from pathlib import Path

import faicons as fa
from shiny import reactive, ui

from core.card_projeto import modal_do_projeto

WWW = Path(__file__).parent.parent / "www"


def card_destaque(input, session, projetos, id_projeto):

    projeto = next(p for p in projetos if p["id"] == id_projeto)
    modo = projeto["modo"]
    id_bt = f"bt_destaque_{id_projeto}"

    # SERVER ------------------------------------------------------------------

    if modo in ("app", "pdf"):

        @reactive.effect
        @reactive.event(input[id_bt])
        def _():
            modal_do_projeto(projeto["titulo"], projeto["link"], pdf=modo == "pdf")

        botao = ui.input_action_button(
            id_bt,
            "Ver PDF" if modo == "pdf" else "Ver projeto",
            icon=fa.icon_svg("file-pdf" if modo == "pdf" else "up-right-from-square"),
            class_="btn-primary btn-sm",
        )
    elif modo == "externo":
        botao = ui.a(
            fa.icon_svg("up-right-from-square"),
            " Ver projeto",
            href=projeto["link"],
            target="_blank",
            class_="btn btn-primary btn-sm",
        )
    else:
        botao = ui.a(
            fa.icon_svg("github"),
            " Ver no GitHub",
            href=projeto["link"],
            target="_blank",
            class_="btn btn-primary btn-sm",
        )

    # UI ----------------------------------------------------------------------

    if (WWW / projeto["print"]).exists():
        imagem = ui.img(src=projeto["print"], alt=f"Print de {projeto['titulo']}")
    else:
        imagem = ui.div("Print em breve", class_="capa-vazia")

    return ui.card(
        ui.card_body(ui.div(imagem, class_="capa"), padding=0, fillable=False),
        ui.card_body(
            ui.h5(projeto["titulo"], class_="mb-0 text-truncate", title=projeto["titulo"]),
            ui.div(
                *[
                    ui.span(selo, class_="badge text-bg-primary" if i == 0 else "badge text-bg-secondary")
                    for i, selo in enumerate(projeto["selos"])
                ],
                class_="d-flex flex-wrap gap-1",
            ),
            ui.p(projeto["descricao"], class_="text-muted mb-0 descricao-2-linhas"),
            ui.div(botao),
            fillable=False,
            gap="0.5rem",
        ),
        id=f"card_destaque_{id_projeto}",
        class_="card-projeto",
    )
