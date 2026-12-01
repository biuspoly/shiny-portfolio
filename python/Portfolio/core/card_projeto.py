# Card de projeto, usado por todas as páginas de projetos (versão Python do core/card_projeto.R).
# Recebe a lista de dicionários da página e o id do projeto; lê o dicionário daquele projeto.
#
# Chaves esperadas em cada dicionário:
#   id, titulo, descricao, detalhes, print
#   logo   -> lista de arquivos, um por linguagem   (ex.: ["powerbi.svg", "r.svg", "python.svg"])
#   link   -> um endereço por versão
#   rotulo -> o texto do botão de cada versão  ("" usa o texto padrão)
#   modo   -> o modo de cada versão:
#             "app" (abre no modal), "pdf" (o PDF sozinho no modal), "repo" (GitHub em nova aba),
#             "externo" (site em nova aba), "em_breve" (botão desligado) ou "sem_link" (sem botão)
#   selos  -> opcional: textos curtos abaixo do título (ex.: ["Shiny Python", "Polars"])

from pathlib import Path

import faicons as fa
from shiny import reactive, ui

WWW = Path(__file__).parent.parent / "www"


def modal_do_projeto(titulo, link, pdf=False):
    """Modal grande com o projeto num iframe. No rodapé, o mesmo endereço numa aba nova."""
    ui.modal_show(
        ui.modal(
            ui.tags.iframe(src=link + "#view=FitH" if pdf else link, class_="modal-projeto-iframe"),
            title=titulo,
            size="xl",
            easy_close=True,
            footer=ui.TagList(
                ui.a(
                    fa.icon_svg("up-right-from-square"),
                    " Abrir em nova aba",
                    href=link,
                    target="_blank",
                    class_="btn btn-outline-secondary btn-sm",
                ),
                ui.modal_button("Fechar"),
            ),
        )
    )


def grade_projetos(titulo, *cards):
    """Título da página e grade dos cards, num container centralizado (a mesma margem dos dois lados).

    O ui.layout_columns dá a cada card uma fração fixa da linha: 4 por linha em tela grande, 3, 2 e 1 no
    celular. Uma página com 1 ou 2 cards não os estica: o card tem o mesmo tamanho em todas as páginas.
    (O ui.layout_column_wrap não serve: as colunas dele esticam para ocupar a linha.)"""
    return ui.div(
        ui.h2(titulo, class_="mb-3"),
        ui.layout_columns(*cards, col_widths={"sm": 12, "md": 6, "lg": 4, "xxl": 3}, gap="1.75rem", fill=False),
        class_="container py-4",
    )


def card_projeto(input, session, projetos, id_projeto):

    projeto = next(p for p in projetos if p["id"] == id_projeto)

    logos = projeto["logo"]
    links = projeto["link"]
    rotulos = projeto["rotulo"]
    modos = projeto["modo"]
    selos = projeto.get("selos", [])

    # SERVER ------------------------------------------------------------------

    # Versão no modo app ou pdf: o botão abre o projeto no modal grande
    def abrir_modal(posicao):
        id_bt = f"bt_ver_{id_projeto}_{posicao}"

        @reactive.effect
        @reactive.event(input[id_bt])
        def _():
            modal_do_projeto(projeto["titulo"], links[posicao], pdf=modos[posicao] == "pdf")

    for posicao, modo in enumerate(modos):
        if modo in ("app", "pdf"):
            abrir_modal(posicao)

    # Botões das versões --------------------------------------------------------

    def botao_ver(posicao):
        rotulo = rotulos[posicao]
        modo = modos[posicao]
        id_bt = f"bt_ver_{id_projeto}_{posicao}"

        if modo in ("app", "pdf"):
            return ui.input_action_button(
                id_bt,
                rotulo or ("Ver PDF" if modo == "pdf" else "Ver projeto"),
                icon=fa.icon_svg("file-pdf" if modo == "pdf" else "up-right-from-square"),
                class_="btn-primary btn-sm",
            )
        if modo == "repo":
            # o GitHub não abre dentro de modal: abre o repositório em nova aba
            return ui.a(
                fa.icon_svg("github"),
                rotulo or "Ver no GitHub",
                href=links[posicao],
                target="_blank",
                class_="btn btn-primary btn-sm",
            )
        if modo == "externo":
            # sites que não deixam abrir dentro de iframe (Power BI, RPubs): abre em nova aba
            return ui.a(
                fa.icon_svg("up-right-from-square"),
                rotulo or "Ver projeto",
                href=links[posicao],
                target="_blank",
                class_="btn btn-primary btn-sm",
            )
        if modo == "em_breve":
            return ui.input_action_button(
                id_bt,
                f"{rotulo} (em breve)" if rotulo else "Em breve",
                icon=fa.icon_svg("clock"),
                disabled=True,
                class_="btn-primary btn-sm",
            )
        return None  # sem_link

    # Para os cards terem todos a mesma altura, a linha de botões tem sempre dois:
    # com uma versão, o botão dela; com várias, "Versões", que abre um popover com um botão por versão.
    versoes = [botao for botao in (botao_ver(posicao) for posicao in range(len(links))) if botao is not None]

    if len(versoes) > 1:
        principal = ui.popover(
            ui.tags.button(
                fa.icon_svg("layer-group"), f"Versões ({len(versoes)})", type="button", class_="btn btn-primary btn-sm"
            ),
            ui.div(*versoes, class_="d-grid gap-2"),
            title="Versões",
            placement="bottom",
        )
    else:
        principal = versoes[0] if versoes else None

    # Detalhes num popover: o card não cresce ao abrir
    detalhes = ui.popover(
        ui.tags.button(fa.icon_svg("circle-info"), "Detalhes", type="button", class_="btn btn-sm btn-detalhes"),
        ui.p(projeto["descricao"], class_="fw-semibold"),
        ui.p(projeto["detalhes"], class_="mb-0"),
        title=projeto["titulo"],
        placement="auto",
    )

    botoes = ui.div(principal, detalhes, class_="d-flex gap-2")

    # Capa: print com os logos no canto superior esquerdo ------------------------

    if (WWW / projeto["print"]).exists():
        imagem = ui.img(src=projeto["print"], alt=f"Print de {projeto['titulo']}")
    else:
        imagem = ui.div("Print em breve", class_="capa-vazia")

    capa = ui.div(
        imagem,
        ui.div(*[ui.img(src=logo, class_="logo-circulo") for logo in logos], class_="capa-logos"),
        class_="capa",
    )

    # UI ----------------------------------------------------------------------

    em_breve = all(modo == "em_breve" for modo in modos)

    return ui.card(
        # Capa sem espaço interno: o print encosta nas bordas do card
        ui.card_body(capa, padding=0, fillable=False),
        ui.card_body(
            # Título em 1 linha e descrição em 2: o texto inteiro fica no "Detalhes"
            ui.h5(projeto["titulo"], class_="mb-0 text-truncate", title=projeto["titulo"]),
            ui.div(
                *[
                    ui.span(selo, class_="badge text-bg-primary" if i == 0 else "badge text-bg-secondary")
                    for i, selo in enumerate(selos)
                ],
                class_="d-flex flex-wrap gap-1",
            )
            if selos
            else None,
            ui.p(projeto["descricao"], class_="text-muted mb-0 descricao-2-linhas"),
            botoes,
            fillable=False,
            gap="0.5rem",
        ),
        id=f"card_projeto_{id_projeto}",
        class_="card-projeto" + (" card-em-breve" if em_breve else ""),
    )
